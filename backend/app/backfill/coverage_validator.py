"""
Coverage verification service — compares API availability with local storage.

Determines per-source coverage metrics and identifies missing disclosures.
"""

import logging
from datetime import datetime, date, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.ingestion.sources.capitol_trades import CapitolTradesSource
from app.models.entities import SourceCoverage, Trade

logger = logging.getLogger(__name__)


def _parse_date(val) -> date | None:
    """Convert string or date to Python date object."""
    if val is None:
        return None
    if isinstance(val, date):
        return val
    if isinstance(val, str):
        try:
            return datetime.strptime(val, "%Y-%m-%d").date()
        except ValueError:
            return None
    return None


class CoverageValidator:
    """Verifies coverage by comparing source API totals with local DB."""

    def __init__(self, db: Session):
        self.db = db

    def get_capitol_trades_api_coverage(self) -> dict:
        """Query CapitolTrades API for total available records."""
        source = CapitolTradesSource(user_agent=settings.sec_user_agent)
        try:
            page_data = source.fetch_page(page=1, per_page=100)
            total_pages = page_data["total_pages"]
            total_available = total_pages * 100
            return {
                "source": "capitol_trades",
                "total_available": total_available,
                "total_pages": total_pages,
                "available": True,
            }
        except Exception as e:
            logger.warning("Failed to query CapitolTrades API: %s", e)
            return {
                "source": "capitol_trades",
                "total_available": None,
                "total_pages": None,
                "available": False,
                "error": str(e),
            }

    def get_db_coverage(self, source: str) -> dict:
        """Query local DB for stored records per source."""
        row = (
            self.db.query(
                func.count(Trade.id).label("total_stored"),
                func.min(Trade.transaction_date).label("earliest"),
                func.max(Trade.transaction_date).label("latest"),
            )
            .filter(Trade.source_system == source)
            .first()
        )
        return {
            "source": source,
            "total_stored": row.total_stored if row else 0,
            "earliest_stored": str(row.earliest) if row and row.earliest else None,
            "latest_stored": str(row.latest) if row and row.latest else None,
        }

    def compute_coverage(self, source: str) -> dict:
        """Compare API vs DB coverage for a source."""
        api = self.get_capitol_trades_api_coverage() if source == "capitol_trades" else {}
        db = self.get_db_coverage(source)

        total_available = api.get("total_available")
        total_stored = db["total_stored"]

        if total_available and total_available > 0:
            coverage_pct = round((total_stored / total_available) * 100, 2)
        else:
            coverage_pct = None

        return {
            "source": source,
            "total_available": total_available,
            "total_stored": total_stored,
            "earliest_stored": db["earliest_stored"],
            "latest_stored": db["latest_stored"],
            "coverage_pct": coverage_pct,
            "last_verified_at": datetime.now(timezone.utc).isoformat(),
        }

    def save_coverage(self, source: str):
        """Compute and persist coverage metrics for a source."""
        coverage = self.compute_coverage(source)
        sc = self.db.query(SourceCoverage).filter(SourceCoverage.source == source).first()
        if not sc:
            sc = SourceCoverage(source=source)
            self.db.add(sc)
        sc.total_available = coverage["total_available"]
        sc.total_stored = coverage["total_stored"]
        sc.earliest_stored = _parse_date(coverage["earliest_stored"])
        sc.latest_stored = _parse_date(coverage["latest_stored"])
        sc.coverage_pct = coverage["coverage_pct"]
        sc.last_verified_at = datetime.now(timezone.utc)
        self.db.commit()
        return coverage

    def run_full_audit(self) -> dict:
        """Run coverage audit for all sources."""
        sources = ["capitol_trades"]
        results = {}
        for source in sources:
            results[source] = self.save_coverage(source)
        return results
