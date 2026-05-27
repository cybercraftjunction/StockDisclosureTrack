import logging
import re

from sqlalchemy.orm import Session

from app.config import settings
from app.ingestion.pipeline import IngestionPipeline
from app.ingestion.sources.house_stock_watcher import HouseStockWatcherSource
from app.ingestion.sources.sec_edgar import SecEdgarSource
from app.ingestion.sources.senate_stock_watcher import SenateStockWatcherSource
from app.models.entities import Individual, Organization, PersonType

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

    def sync_house(self, limit: int = 100) -> dict:
        source = HouseStockWatcherSource(user_agent=settings.sec_user_agent)
        rows = source.fetch_transactions(limit=limit)
        return self._ingest_rows(rows, "house_stock_watcher")

    def sync_senate(self, limit: int = 100) -> dict:
        source = SenateStockWatcherSource(user_agent=settings.sec_user_agent)
        rows = source.fetch_transactions(limit=limit)
        return self._ingest_rows(rows, "senate_stock_watcher")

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

    def _ingest_rows(self, rows: list[dict], source_name: str) -> dict:
        ingested = 0
        skipped = 0
        for row in rows:
            try:
                _upsert_individual(self.db, row)
                if self.pipeline.ingest_trade_record(row):
                    ingested += 1
                else:
                    skipped += 1
            except Exception as e:
                logger.warning("Skip row %s: %s", row.get("ticker"), e)
                skipped += 1
        self.pipeline.commit()
        return {
            "source": source_name,
            "fetched": len(rows),
            "ingested": ingested,
            "skipped": skipped,
        }
