from django.urls import path
from .views import (
    GenerationJobListCreateView,
    LoginView,
    MeView,
    QueueStatusView,
    RegisterView,
    WorkerJobUpdateView,
)

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("queue/status/", QueueStatusView.as_view(), name="queue-status"),
    path("jobs/", GenerationJobListCreateView.as_view(), name="jobs-list-create"),
    path("internal/jobs/<uuid:job_id>/update/", WorkerJobUpdateView.as_view(), name="worker-job-update"),
]
