from django.contrib import admin
from .models import GenerationJob


@admin.register(GenerationJob)
class GenerationJobAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "worker_id", "style", "created_at", "completed_at")
    list_filter = ("status", "style", "worker_id")
    search_fields = ("prompt", "user__username", "worker_id")
