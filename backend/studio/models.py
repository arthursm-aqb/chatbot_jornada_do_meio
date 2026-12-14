import uuid
from django.contrib.auth import get_user_model
from django.db import models

User = get_user_model()


class GenerationJob(models.Model):
    class Status(models.TextChoices):
        QUEUED = "QUEUED", "Na Fila"
        PROCESSING = "PROCESSING", "Processando"
        COMPLETED = "COMPLETED", "Concluído"
        FAILED = "FAILED", "Falhou"

    class Style(models.TextChoices):
        CINEMATIC = "cinematic", "Cinematográfico"
        PHOTOREALISTIC = "photorealistic", "Fotorrealista"
        ANIME = "anime", "Anime"
        CYBERPUNK = "cyberpunk", "Cyberpunk"
        OIL_PAINTING = "oil_painting", "Pintura a Óleo"
        RENDER_3D = "3d_render", "Render 3D"

    class MediaType(models.TextChoices):
        IMAGE = "image", "Imagem"
        VIDEO = "video", "Vídeo"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="generation_jobs")
    prompt = models.TextField()
    negative_prompt = models.TextField(blank=True, default="")
    media_type = models.CharField(max_length=16, choices=MediaType.choices, default=MediaType.IMAGE)
    style = models.CharField(max_length=32, choices=Style.choices, default=Style.CINEMATIC)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.QUEUED)
    worker_id = models.CharField(max_length=100, blank=True, default="")
    image = models.ImageField(upload_to="generations/", null=True, blank=True)
    video = models.FileField(upload_to="generations/videos/", null=True, blank=True)
    error_message = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"[{self.status}] {self.user.username}: {self.prompt[:40]}"
