from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "glowbook",
    broker=settings.celery_broker(),
    backend=settings.celery_backend(),
    include=["app.tasks.email_tasks", "app.tasks.winback_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "winback-daily": {
            "task": "app.tasks.winback_tasks.run_winback_campaigns",
            "schedule": crontab(hour=9, minute=0),
        },
        "expire-gift-cards": {
            "task": "app.tasks.email_tasks.expire_gift_cards",
            "schedule": crontab(hour=1, minute=0),
        },
    },
)
