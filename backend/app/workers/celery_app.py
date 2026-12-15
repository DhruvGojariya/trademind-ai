"""Celery background worker configuration and tasks."""

from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "trademind_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)


@celery_app.task(name="trademind.evaluate_expired_predictions")
def evaluate_expired_predictions_task() -> dict:
    from app.core.database import SessionLocal
    from app.services.prediction_service import evaluate_pending_predictions

    db = SessionLocal()
    try:
        updated = evaluate_pending_predictions(db)
        return {"evaluated": updated}
    finally:
        db.close()
