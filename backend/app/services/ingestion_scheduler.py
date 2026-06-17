"""
Ingestion scheduler — owns all recurring sync jobs.

Uses APScheduler AsyncIOScheduler. Keeps scheduling separate from
the ingestion pipeline and FastAPI application logic.
"""

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED

from app.config import settings
from app.database import SessionLocal
from app.services.source_health_service import SourceHealthService

logger = logging.getLogger(__name__)


def _on_job_event(event):
    """Global event listener for job execution and error events."""
    if event.exception:
        logger.warning(
            "Scheduler job %s failed: %s",
            event.job_id,
            event.exception,
        )
    else:
        logger.info("Scheduler job %s completed successfully", event.job_id)


def _run_sync(source: str, sync_fn, **kwargs):
    """Execute a sync job with isolated DB session and error handling.

    Each job creates its own session. Failures never propagate.
    Tracks duration, parser failures, and updates source health.
    """
    db = SessionLocal()
    health_service = SourceHealthService()
    try:
        start = datetime.now(timezone.utc)
        logger.info("Scheduler sync starting", extra={"source": source})

        result = sync_fn(db, **kwargs)

        duration = (datetime.now(timezone.utc) - start).total_seconds()
        logger.info(
            "Scheduler sync completed",
            extra={
                "source": source,
                "ingested": result.get("ingested", 0),
                "skipped": result.get("skipped", 0),
                "errors": result.get("errors", 0),
                "duration_seconds": round(duration, 2),
            },
        )

        parser_failures = result.get("parser_failures", 0)
        newest_disclosure = result.get("newest_disclosure_date")
        newest_transaction = result.get("newest_transaction_date")

        health_service.update_after_sync(
            db=db,
            source=source,
            result=result,
            newest_disclosure=newest_disclosure,
            newest_transaction=newest_transaction,
            duration_seconds=duration,
            parser_failures=parser_failures,
        )

        return result
    except Exception as exc:
        logger.warning("Scheduler sync failed for %s: %s", source, exc)
        health_service.update_after_sync(
            db=db,
            source=source,
            result={"error": str(exc)},
        )
        return {"source": source, "error": str(exc)}
    finally:
        db.close()


def _sync_capitol_exposed(db):
    from app.services.sync_service import LiveSyncService
    sync = LiveSyncService(db)
    return sync.sync_capitol_exposed(limit=500)


def _sync_house_disclosures(db):
    from app.services.sync_service import LiveSyncService
    sync = LiveSyncService(db)
    return sync.sync_house_disclosures(limit=50, lookback_days=90)


def _sync_capitol_trades(db):
    from app.services.sync_service import LiveSyncService
    sync = LiveSyncService(db)
    return sync.sync_capitol_trades(limit=200)


class IngestionScheduler:
    """Owns all scheduled sync jobs.

    Scheduler failures never prevent the API from serving requests.
    """

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self._setup_jobs()

    def _setup_jobs(self):
        """Configure all recurring sync jobs."""
        self.scheduler.add_job(
            _run_sync,
            "interval",
            hours=settings.capitol_exposed_sync_hours,
            args=["capitol_exposed", _sync_capitol_exposed],
            id="sync_capitol_exposed",
            name="CapitolExposed sync",
            max_instances=1,
            coalesce=True,
            misfire_grace_time=3600,
            next_run_time=datetime.now(timezone.utc),
        )

        self.scheduler.add_job(
            _run_sync,
            "interval",
            hours=settings.house_disclosures_sync_hours,
            args=["house_disclosures", _sync_house_disclosures],
            id="sync_house_disclosures",
            name="House Disclosures sync",
            max_instances=1,
            coalesce=True,
            misfire_grace_time=3600,
        )

        self.scheduler.add_job(
            _run_sync,
            "interval",
            hours=settings.capitol_trades_sync_hours,
            args=["capitol_trades", _sync_capitol_trades],
            id="sync_capitol_trades",
            name="CapitolTrades sync",
            max_instances=1,
            coalesce=True,
            misfire_grace_time=3600,
        )

    def start(self):
        """Start the scheduler. Safe to call multiple times."""
        try:
            self.scheduler.add_listener(_on_job_event, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)
            self.scheduler.start()
            jobs = self.scheduler.get_jobs()
            logger.info(
                "Ingestion scheduler started with %d jobs: %s",
                len(jobs),
                [f"{j.id} (every {j.trigger})" for j in jobs],
            )
        except Exception as exc:
            logger.warning("Failed to start ingestion scheduler: %s", exc)

    def shutdown(self):
        """Gracefully shut down the scheduler."""
        try:
            self.scheduler.shutdown(wait=False)
            logger.info("Ingestion scheduler shut down")
        except Exception as exc:
            logger.warning("Error shutting down scheduler: %s", exc)

    def get_status(self) -> dict:
        """Return current scheduler status for monitoring."""
        try:
            jobs = self.scheduler.get_jobs()
            job_list = []
            for j in jobs:
                next_run = getattr(j, "next_run_time", None)
                job_list.append({
                    "id": j.id,
                    "name": j.name,
                    "next_run_time": str(next_run) if next_run else None,
                    "trigger": str(j.trigger),
                })
            return {
                "running": self.scheduler.running,
                "job_count": len(job_list),
                "jobs": job_list,
            }
        except Exception as exc:
            return {"running": False, "error": str(exc)}
