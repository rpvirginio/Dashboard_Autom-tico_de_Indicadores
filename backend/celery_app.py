import os

from celery import Celery
from celery.schedules import crontab
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")

celery_app = Celery(
    "saas_kpi",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["backend.tasks"],
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    beat_schedule={
        "sync-data-hourly": {
            "task": "backend.tasks.sync_all_sources",
            "schedule": crontab(minute=0),
        },
        "check-alerts-every-30-min": {
            "task": "backend.tasks.evaluate_alerts",
            "schedule": crontab(minute="*/30"),
        },
        "send-weekly-report": {
            "task": "backend.tasks.send_weekly_report",
            "schedule": crontab(day_of_week="mon", hour=8, minute=0),
        },
    },
)

