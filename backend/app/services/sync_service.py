import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.ingestion.pipeline import IngestionPipeline
from app.ingestion.sources.sec_edgar import SecEdgarSource
from app.ingestion.sources.capitol_trades import CapitolTradesSource
from app.ingestion.sources.house_disclosure import HouseDisclosureSource
from app.ingestion.sources.capitol_exposed import CapitolExposedSource
from app.models.entities import Individual, Organization, PersonType, SyncCheckpoint, SyncRun
from app.services.source_health_service import SourceHealthService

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


class LiveSyncService:
    def __init__(self, db: Session):
        self.db = db
        self.pipeline = IngestionPipeline(db)

    def sync_sec_insiders(self, limit_per_person: int = 5) -> dict:
        source = SecEdgarSource(user_agent=settings.sec_user_agent)
        ingested = 0
        skipped = 0
        errors = 0
        for slug in source.insider_map:
            try:
                rows = source.fetch_recent_form4(slug, limit=limit_per_person)
                for row in rows:
                    _upsert_individual(self.db, {
                        "individual_slug": slug,
                        "full_name": slug.replace("-", " ").title(),
                        "person_type": "insider",
                        "title": "Executive",
                        "organization_name": row.get("company_name"),
                    })
                    result = self.pipeline.ingest_trade_record(row)
                    if result:
                        ingested += 1
                    else:
                        skipped += 1
            except Exception as e:
                logger.exception("SEC sync failed for %s: %s", slug, e)
                errors += 1
        self.pipeline.commit()
        return {"source": "sec_edgar", "ingested": ingested, "skipped": skipped, "errors": errors}

    def sync_capitol_trades(self, limit: int = 100) -> dict:
        source = CapitolTradesSource(user_agent=settings.sec_user_agent)
        if limit > 200:
            rows = source.fetch_all_pages(max_pages=(limit // 50) + 10)
        else:
            rows = source.fetch_transactions(limit=limit)
        return self._ingest_rows(rows, "capitol_trades")

    def sync_capitol_trades_incremental(self, max_pages: int = 50) -> dict:
        """Incremental sync — watermark-based checkpoint.

        Fetches pages newest-first, stops when reaching records older than
        the last processed disclosure_date. Checkpoint is preserved after
        successful sync for the next run.
        """
        source_name = "capitol_trades"
        source = CapitolTradesSource(user_agent=settings.sec_user_agent)

        run = SyncRun(
            run_type="incremental",
            source=source_name,
            started_at=datetime.now(timezone.utc),
            status="running",
        )
        self.db.add(run)
        self.db.commit()

        # Load checkpoint — get watermark (use disclosure_date, not transaction_date)
        cp = self.db.query(SyncCheckpoint).filter(SyncCheckpoint.source == source_name).first()
        watermark = cp.last_disclosure_date if cp else None
        logger.debug("Watermark: %s", watermark or "none (first run)")

        ingested = 0
        skipped = 0
        errors = 0
        page = 1
        stop_fetching = False
        max_disclosure_date_seen = watermark

        try:
            while page <= max_pages and not stop_fetching:
                page_data = source.fetch_page(page=page, per_page=100)
                trades = page_data["trades"]
                total_pages = page_data["total_pages"]

                if not trades:
                    break

                for row in trades:
                    disc_date = row.get("disclosure_date")

                    # Stop if we've reached records older than watermark
                    if watermark and disc_date and disc_date < watermark:
                        stop_fetching = True
                        break

                    try:
                        _upsert_individual(self.db, row)
                        result = self.pipeline.ingest_trade_record(row)
                        if result:
                            ingested += 1
                        else:
                            skipped += 1

                        # Track newest disclosure date seen
                        if disc_date and (max_disclosure_date_seen is None or disc_date > max_disclosure_date_seen):
                            max_disclosure_date_seen = disc_date
                    except Exception as e:
                        logger.warning("Skip row %s: %s", row.get("ticker"), e)
                        errors += 1

                self.pipeline.commit()

                # Save checkpoint with watermark
                if max_disclosure_date_seen:
                    if not cp:
                        cp = SyncCheckpoint(source=source_name)
                        self.db.add(cp)
                    cp.last_disclosure_date = max_disclosure_date_seen
                    cp.last_sync_at = datetime.now(timezone.utc)
                    cp.total_records_synced = (cp.total_records_synced or 0) + ingested
                    self.db.commit()

                if page >= total_pages:
                    break
                page += 1

            # Update run status (checkpoint preserved, not deleted)
            run.finished_at = datetime.now(timezone.utc)
            run.records_found = ingested + skipped
            run.records_inserted = ingested
            run.records_skipped = skipped
            run.errors = errors
            run.status = "success" if errors == 0 else "partial"
            if run.started_at:
                started = run.started_at
                if started.tzinfo is None:
                    started = started.replace(tzinfo=timezone.utc)
                run.duration_seconds = (run.finished_at - started).total_seconds()
            self.db.commit()

        except Exception as e:
            logger.exception("Incremental sync failed at page %d: %s", page, e)
            run.finished_at = datetime.now(timezone.utc)
            run.status = "failed"
            run.error_message = str(e)
            self.db.commit()
            raise

        return {
            "source": source_name,
            "pages_processed": page,
            "ingested": ingested,
            "skipped": skipped,
            "errors": errors,
            "watermark": str(max_disclosure_date_seen) if max_disclosure_date_seen else None,
            "status": "success" if errors == 0 else "partial",
        }

    def sync_capitol_exposed(self, limit: int = 1000, member_slugs: list[str] | None = None) -> dict:
        """Sync trades from CapitolExposed API.

        If member_slugs is provided, fetches trades only for those members.
        Otherwise fetches all trades via the global trades endpoint.
        """
        source = CapitolExposedSource()
        if member_slugs:
            rows = []
            for slug in member_slugs:
                logger.info("Fetching CapitolExposed trades for %s", slug)
                rows.extend(source.fetch_member_trades(slug, limit=limit))
        else:
            rows = source.fetch_all_trades(limit=limit)
        return self._ingest_rows(rows, "capitol_exposed")

    def sync_house_disclosures(self, limit: int = 50, lookback_days: int = 90) -> dict:
        source = HouseDisclosureSource(user_agent=settings.sec_user_agent)
        rows = source.fetch_transactions(limit=limit, lookback_days=lookback_days)
        return self._ingest_rows(rows, "house_disclosure")

    def _ingest_rows(self, rows: list[dict], source_name: str) -> dict:
        ingested = 0
        skipped = 0
        parser_failures = 0
        newest_disclosure = None
        newest_transaction = None
        for row in rows:
            disc_date = row.get("disclosure_date")
            tx_date = row.get("transaction_date")
            if disc_date and (newest_disclosure is None or disc_date > newest_disclosure):
                newest_disclosure = disc_date
            if tx_date and (newest_transaction is None or tx_date > newest_transaction):
                newest_transaction = tx_date
            try:
                _upsert_individual(self.db, row)
                if self.pipeline.ingest_trade_record(row):
                    ingested += 1
                else:
                    skipped += 1
            except Exception as e:
                logger.warning("Skip row %s: %s", row.get("ticker"), e)
                skipped += 1
                parser_failures += 1
        self.pipeline.commit()

        result = {
            "source": source_name,
            "fetched": len(rows),
            "ingested": ingested,
            "skipped": skipped,
            "parser_failures": parser_failures,
        }

        health = SourceHealthService()
        health.update_after_sync(
            self.db,
            source_name,
            result,
            newest_disclosure=newest_disclosure,
            newest_transaction=newest_transaction,
            parser_failures=parser_failures,
        )

        return result
