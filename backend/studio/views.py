import base64
import logging
from django.conf import settings
from django.core.files.base import ContentFile
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import GenerationJob
from .rabbitmq import get_queue_status, publish_generation_job
from .serializers import GenerationJobSerializer, LoginSerializer, RegisterSerializer

logger = logging.getLogger("studio.views")


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        logger.info("[AUTH] Novo usuário cadastrado: %s", user.username)
        return Response(
            {
                "token": token.key,
                "user": {"id": user.id, "username": user.username, "email": user.email},
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        token, _ = Token.objects.get_or_create(user=user)
        logger.info("[AUTH] Login realizado: %s", user.username)
        return Response(
            {
                "token": token.key,
                "user": {"id": user.id, "username": user.username, "email": user.email},
            }
        )


class MeView(APIView):
    def get(self, request):
        user = request.user
        return Response({"id": user.id, "username": user.username, "email": user.email})


class QueueStatusView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response(get_queue_status())


class GenerationJobListCreateView(APIView):
    def get(self, request):
        jobs = GenerationJob.objects.filter(user=request.user)[:40]
        serializer = GenerationJobSerializer(jobs, many=True, context={"request": request})
        return Response(serializer.data)

    def post(self, request):
        serializer = GenerationJobSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        job = serializer.save(user=request.user, status=GenerationJob.Status.QUEUED)

        payload = {
            "job_id": str(job.id),
            "username": request.user.username,
            "prompt": job.prompt,
            "negative_prompt": job.negative_prompt,
            "media_type": job.media_type,
            "style": job.style,
            "created_at": job.created_at.isoformat(),
        }

        try:
            publish_generation_job(payload)
        except Exception as exc:
            job.status = GenerationJob.Status.FAILED
            job.error_message = f"Falha ao publicar no RabbitMQ: {exc}"
            job.completed_at = timezone.now()
            job.save(update_fields=["status", "error_message", "completed_at"])
            logger.error("[PRODUCER] Erro ao publicar job %s: %s", job.id, exc)
            return Response(
                {
                    "detail": "Não foi possível enfileirar o pedido no RabbitMQ. Verifique se o broker está rodando.",
                    "job": GenerationJobSerializer(job, context={"request": request}).data,
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            GenerationJobSerializer(job, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class WorkerJobUpdateView(APIView):
    """Endpoint interno chamado pelos workers consumidores para atualizar o status e entregar a imagem gerada."""

    permission_classes = [permissions.AllowAny]

    def post(self, request, job_id):
        secret = request.headers.get("X-Worker-Secret", "")
        if secret != settings.WORKER_SHARED_SECRET:
            return Response({"detail": "Worker não autorizado."}, status=status.HTTP_403_FORBIDDEN)

        job = get_object_or_404(GenerationJob, id=job_id)
        new_status = request.data.get("status")
        worker_id = request.data.get("worker_id", "")

        if new_status == GenerationJob.Status.PROCESSING:
            job.status = GenerationJob.Status.PROCESSING
            job.worker_id = worker_id
            job.started_at = timezone.now()
            job.error_message = ""
            job.save(update_fields=["status", "worker_id", "started_at", "error_message"])
            logger.info("[GATEWAY] Job %s iniciado pelo consumidor %s", job.id, worker_id)

        elif new_status == GenerationJob.Status.COMPLETED:
            image_b64 = request.data.get("image_base64")
            video_b64 = request.data.get("video_base64")
            if image_b64:
                if "," in image_b64:
                    image_b64 = image_b64.split(",", 1)[1]
                image_bytes = base64.b64decode(image_b64)
                job.image.save(f"{job.id}.png", ContentFile(image_bytes), save=False)
            if video_b64:
                if "," in video_b64:
                    video_b64 = video_b64.split(",", 1)[1]
                video_bytes = base64.b64decode(video_b64)
                job.video.save(f"{job.id}.mp4", ContentFile(video_bytes), save=False)

            job.status = GenerationJob.Status.COMPLETED
            job.worker_id = worker_id or job.worker_id
            job.completed_at = timezone.now()
            job.error_message = ""
            job.save()
            logger.info("[GATEWAY] Job %s concluído pelo consumidor %s", job.id, job.worker_id)

        elif new_status == GenerationJob.Status.FAILED:
            job.status = GenerationJob.Status.FAILED
            job.worker_id = worker_id or job.worker_id
            job.error_message = request.data.get("error_message", "Erro desconhecido no worker.")
            job.completed_at = timezone.now()
            job.save(update_fields=["status", "worker_id", "error_message", "completed_at"])
            logger.warning("[GATEWAY] Job %s falhou no consumidor %s: %s", job.id, job.worker_id, job.error_message)

        else:
            return Response({"detail": "Status inválido."}, status=status.HTTP_400_BAD_REQUEST)

        return Response(GenerationJobSerializer(job, context={"request": request}).data)
