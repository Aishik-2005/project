"""Celery background tasks for scheduled SLA monitoring and proactive escalation."""
import asyncio
import json
import logging
from app.workers.celery_app import celery_app
from app.database.session import AsyncSessionLocal
from app.services.escalation_service import EscalationService

logger = logging.getLogger(__name__)


async def _run_monitor_async() -> int:
    async with AsyncSessionLocal() as db:
        dispatched = await EscalationService.evaluate_and_dispatch_proactive_escalations(db)
        return dispatched


@celery_app.task(
    name="app.workers.tasks.run_proactive_sla_monitor",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
)
def run_proactive_sla_monitor(self):
    """Periodic task that evaluates open grievances for SLA breach risk and dispatches escalations."""
    try:
        dispatched = asyncio.run(_run_monitor_async())
        logger.info("Proactive SLA Monitor completed: %d escalations dispatched/promoted.", dispatched)
        return {"status": "ok", "escalations_dispatched": dispatched}
    except Exception as exc:
        logger.exception("Error in Proactive SLA Monitor task")
        raise self.retry(exc=exc)
