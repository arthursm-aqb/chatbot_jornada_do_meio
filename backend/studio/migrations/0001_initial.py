import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="GenerationJob",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("prompt", models.TextField()),
                ("negative_prompt", models.TextField(blank=True, default="")),
                (
                    "media_type",
                    models.CharField(
                        choices=[("image", "Imagem"), ("video", "Vídeo")],
                        default="image",
                        max_length=16,
                    ),
                ),
                (
                    "style",
                    models.CharField(
                        choices=[
                            ("cinematic", "Cinematográfico"),
                            ("photorealistic", "Fotorrealista"),
                            ("anime", "Anime"),
                            ("cyberpunk", "Cyberpunk"),
                            ("oil_painting", "Pintura a Óleo"),
                            ("3d_render", "Render 3D"),
                        ],
                        default="cinematic",
                        max_length=32,
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("QUEUED", "Na Fila"),
                            ("PROCESSING", "Processando"),
                            ("COMPLETED", "Concluído"),
                            ("FAILED", "Falhou"),
                        ],
                        default="QUEUED",
                        max_length=16,
                    ),
                ),
                ("worker_id", models.CharField(blank=True, default="", max_length=100)),
                ("image", models.ImageField(blank=True, null=True, upload_to="generations/")),
                ("video", models.FileField(blank=True, null=True, upload_to="generations/videos/")),
                ("error_message", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="generation_jobs",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["-created_at"],
            },
        ),
    ]
