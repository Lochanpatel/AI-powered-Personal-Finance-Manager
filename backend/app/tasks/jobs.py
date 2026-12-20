from app.tasks.celery_app import celery_app


@celery_app.task(name="financeai.health_check")
def health_check() -> str:
    """Operational smoke task; user-facing scheduled jobs require configured email delivery."""
    return "ok"
