"""Celery application configuration for CivicPredict background processing."""
from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "civicpredict",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "proactive-sla-monitor-every-5-minutes": {
            "task": "app.workers.tasks.run_proactive_sla_monitor",
            "schedule": crontab(minute="*/5"),
        },
    },
)
