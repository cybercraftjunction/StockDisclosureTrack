"""
Historical backfill service with checkpoint-based resume.

Imports entire disclosure history from configured sources,
saving progress after each page for crash recovery.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.ingestion.pipeline import IngestionPipeline
from app.ingestion.sources.capitol_trades import CapitolTradesSource
from app.models.entities import Individual, Organization, PersonType, SyncCheckpoint, SyncRun

logger = logging.getLogger(__name__)


def _upsert_individual(db: Session, record: dict) -> Individual:
    slug = record["individual_slug"]
    ind = db.query(Individual).filter(Individual.slug == slug).first()
    org_name = record.get("organization_name", "U.S. Congress")
    org = db.query(Organization).filter(Organization.name == org_name).first()
    if not org:
        org = Organization(
            name=org_name,
            org_type="government" if "House" in org_name or "Senate" in org_name else "corporate",
        )
        db.add(org)
        db.flush()

    person_type = PersonType(record.get("person_type", "politician"))
    if not ind:
        ind = Individual(
            slug=slug,
            full_name=record["full_name"],
            person_type=person_type,
            title=record.get("title"),
            organization_id=org.id,
            state=record.get("state"),
            party=record.get("party"),
        )
        db.add(ind)
        db.flush()
    return ind


class BackfillService:
    """Historical backfill with checkpoint-based resume."""

    def __init__(self, db: Session):
        self.db = db
        self.pipeline = IngestionPipeline(db)

    def _load_checkpoint(self, source: str) -> dict:
        cp = self.db.query(SyncCheckpoint).filter(SyncCheckpoint.source == source).first()
        if cp:
            return {
                "last_page": cp.last_page,
                "last_transaction_date": cp.last_transaction_date,
                "total_records_synced": cp.total_records_synced,
            }
        return {"last_page": 1, "last_transaction_date": None, "total_records_synced": 0}

    def _save_checkpoint(self, source: str, page: int, records_synced: int):
        cp = self.db.query(SyncCheckpoint).filter(SyncCheckpoint.source == source).first()
        if not cp:
            cp = SyncCheckpoint(source=source)
            self.db.add(cp)
        cp.last_page = page
        cp.last_sync_at = datetime.now(timezone.utc)
        cp.total_records_synced = records_synced
        self.db.commit()

    def _clear_checkpoint(self, source: str):
        cp = self.db.query(SyncCheckpoint).filter(SyncCheckpoint.source == source).first()
        if cp:
            self.db.delete(cp)
            self.db.commit()

    def _start_run(self, source: str, run_type: str) -> SyncRun:
        run = SyncRun(
            run_type=run_type,
            source=source,
            started_at=datetime.now(timezone.utc),
            status="running",
        )
        self.db.add(run)
        self.db.commit()
        return run

    def _finish_run(self, run: SyncRun, **kwargs):
        run.finished_at = datetime.now(timezone.utc)
        if run.started_at:
            started = run.started_at
            if started.tzinfo is None:
                started = started.replace(tzinfo=timezone.utc)
            run.duration_seconds = (run.finished_at - started).total_seconds()
        for k, v in kwargs.items():
            setattr(run, k, v)
        self.db.commit()

    def backfill_capitol_trades(self, max_pages: int = 500) -> dict:
        """Backfill all historical data from CapitolTrades API with checkpoint resume."""
        source_name = "capitol_trades"
        source = CapitolTradesSource(user_agent=settings.sec_user_agent)
        run = self._start_run(source_name, "backfill")
        checkpoint = self._load_checkpoint(source_name)
        start_page = checkpoint["last_page"]
        total_synced = checkpoint["total_records_synced"]

        logger.info(
            "Backfill starting from page %d (%d records already synced)",
            start_page, total_synced,
        )

        inserted = 0
        skipped = 0
        errors = 0
        current_page = start_page

        try:
            while current_page <= max_pages:
                page_data = source.fetch_page(page=current_page, per_page=100)
                trades = page_data["trades"]
                total_pages = page_data["total_pages"]

                if not trades:
                    logger.info("Page %d empty, backfill complete", current_page)
                    break

                for row in trades:
                    try:
                        _upsert_individual(self.db, row)
                        result = self.pipeline.ingest_trade_record(row)
                        if result:
                            inserted += 1
                        else:
                            skipped += 1
                    except Exception as e:
                        logger.warning("Skip row %s: %s", row.get("ticker"), e)
                        errors += 1

                self.pipeline.commit()
                total_synced += len(trades)
                self._save_checkpoint(source_name, current_page + 1, total_synced)

                logger.info(
                    "[%d/%d] Page %d: %d trades ingested (%d total)",
                    current_page, total_pages, current_page, len(trades), total_synced,
                )

                if current_page >= total_pages:
                    logger.info("Reached last page (%d), backfill complete", total_pages)
                    break

                current_page += 1

            self._clear_checkpoint(source_name)
            self._finish_run(
                run,
                records_found=total_synced,
                records_inserted=inserted,
                records_skipped=skipped,
                errors=errors,
                status="success" if errors == 0 else "partial",
            )

        except Exception as e:
            logger.exception("Backfill failed at page %d: %s", current_page, e)
            self._finish_run(run, status="failed", error_message=str(e))
            raise

        summary = {
            "source": source_name,
            "pages_processed": current_page - start_page,
            "records_found": total_synced,
            "records_inserted": inserted,
            "records_skipped": skipped,
            "errors": errors,
            "status": "success" if errors == 0 else "partial",
        }
        logger.info("Backfill complete: %s", summary)
        return summary
