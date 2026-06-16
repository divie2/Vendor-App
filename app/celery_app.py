from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "vendorpay",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        # We'll add task modules here in Phases 2-4
        # "app.tasks.emails",
        # "app.tasks.banking",
        # "app.tasks.payments",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,       # 5 min hard timeout
    task_soft_time_limit=240,  # 4 min soft warning
)
