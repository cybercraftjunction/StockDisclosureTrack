"""
Source health tracking service.

Monitors source freshness, sync history, staleness, and alert levels for each data source.
"""

import logging
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.entities import SourceCoverage

logger = logging.getLogger(__name__)

KNOWN_SOURCES = ["capitol_trades", "capitol_exposed", "house_disclosure", "sec_edgar"]

DEFAULT_THRESHOLDS = {
    "capitol_trades": {"warning_hours": 168, "critical_hours": None, "stale_days": 7},
    "capitol_exposed": {"warning_hours": 24, "critical_hours": 72, "stale_days": 3},
    "house_disclosure": {"warning_hours": 24, "critical_hours": 72, "stale_days": 3},
    "sec_edgar": {"warning_hours": 72, "critical_hours": 168, "stale_days": 7},
}


class SourceHealthService:
    """Tracks and reports source health metrics with configurable alert thresholds."""

    def update_after_sync(
        self,
        db: Session,
        source: str,
        result: dict,
        newest_disclosure: date | None = None,
        newest_transaction: date | None = None,
        duration_seconds: float | None = None,
        parser_failures: int = 0,
    ):
        """Update source health after a sync operation."""
        now = datetime.now(timezone.utc)
        sc = db.query(SourceCoverage).filter(SourceCoverage.source == source).first()
        if not sc:
            sc = SourceCoverage(source=source)
            db.add(sc)
            self._apply_defaults(sc, source)

        sc.last_attempted_sync = now

        error = result.get("error")
        if error:
            sc.failure_count = (sc.failure_count or 0) + 1
            sc.last_error = str(error)[:500]
        else:
            sc.last_successful_sync = now
            sc.last_error = None
            sc.records_fetched = (sc.records_fetched or 0) + result.get("fetched", 0)
            sc.records_ingested = (sc.records_ingested or 0) + result.get("ingested", 0)
            sc.records_skipped = (sc.records_skipped or 0) + result.get("skipped", 0)

        if parser_failures:
            sc.parser_failure_count = (sc.parser_failure_count or 0) + parser_failures
            sc.last_parser_error = result.get("parser_error", "")[:500] if result.get("parser_error") else sc.last_parser_error

        if duration_seconds is not None:
            sc.last_sync_duration_seconds = duration_seconds

        if newest_disclosure:
            sc.newest_disclosure_date = newest_disclosure

        if newest_transaction:
            sc.newest_transaction_date = newest_transaction

        self._check_staleness(db, sc)
        self._compute_alert_level(sc)
        db.commit()

    def _apply_defaults(self, sc: SourceCoverage, source: str):
        """Apply default thresholds for a new source."""
        defaults = DEFAULT_THRESHOLDS.get(source, {})
        sc.stale_threshold_days = defaults.get("stale_days", 7)
        sc.warning_threshold_hours = defaults.get("warning_hours", 24)
        sc.critical_threshold_hours = defaults.get("critical_hours", 72)

    def _check_staleness(self, db: Session, sc: SourceCoverage):
        """Detect stale sources based on newest disclosure date."""
        if not sc.newest_disclosure_date:
            sc.is_stale = False
            return

        threshold = sc.stale_threshold_days or 7
        cutoff = date.today() - timedelta(days=threshold)
        was_stale = sc.is_stale
        sc.is_stale = sc.newest_disclosure_date < cutoff

        if sc.is_stale and not was_stale:
            logger.warning(
                "Source %s is now STALE (newest disclosure: %s, threshold: %d days)",
                sc.source, sc.newest_disclosure_date, threshold,
            )
        elif not sc.is_stale and was_stale:
            logger.info(
                "Source %s is no longer stale (newest disclosure: %s)",
                sc.source, sc.newest_disclosure_date,
            )

    def _compute_alert_level(self, sc: SourceCoverage):
        """Compute alert level based on newest disclosure and configurable thresholds.

        Alert levels:
        - 'ok': newest disclosure within warning threshold
        - 'informational': CapitolTrades stale (known upstream issue)
        - 'warning': newest disclosure exceeds warning_threshold_hours
        - 'critical': newest disclosure exceeds critical_threshold_hours
        """
        old_level = sc.alert_level
        
        if not sc.newest_disclosure_date:
            sc.alert_level = "warning"
            if old_level != sc.alert_level:
                logger.warning(
                    "Source %s alert level changed: %s -> %s (no disclosure date)",
                    sc.source, old_level or "unset", sc.alert_level,
                )
            return

        hours_since = (datetime.now(timezone.utc) - datetime.combine(
            sc.newest_disclosure_date, datetime.min.time()
        ).replace(tzinfo=timezone.utc)).total_seconds() / 3600

        warning_hours = sc.warning_threshold_hours or 24
        critical_hours = sc.critical_threshold_hours

        if critical_hours and hours_since > critical_hours:
            sc.alert_level = "critical"
        elif hours_since > warning_hours:
            if sc.source == "capitol_trades":
                sc.alert_level = "informational"
            else:
                sc.alert_level = "warning"
        else:
            sc.alert_level = "ok"
        
        if old_level != sc.alert_level:
            logger.warning(
                "Source %s alert level changed: %s -> %s",
                sc.source, old_level or "unset", sc.alert_level,
            )

    def get_health_summary(self, db: Session) -> dict:
        """Return per-source health summary."""
        sources = db.query(SourceCoverage).all()
        result = {}
        for sc in sources:
            result[sc.source] = {
                "last_successful_sync": str(sc.last_successful_sync) if sc.last_successful_sync else None,
                "last_attempted_sync": str(sc.last_attempted_sync) if sc.last_attempted_sync else None,
                "newest_disclosure_date": str(sc.newest_disclosure_date) if sc.newest_disclosure_date else None,
                "newest_transaction_date": str(sc.newest_transaction_date) if sc.newest_transaction_date else None,
                "records_fetched": sc.records_fetched or 0,
                "records_ingested": sc.records_ingested or 0,
                "records_skipped": sc.records_skipped or 0,
                "parser_failure_count": sc.parser_failure_count or 0,
                "last_parser_error": sc.last_parser_error,
                "failure_count": sc.failure_count or 0,
                "last_error": sc.last_error,
                "last_sync_duration_seconds": float(sc.last_sync_duration_seconds) if sc.last_sync_duration_seconds else None,
                "is_stale": sc.is_stale,
                "stale_threshold_days": sc.stale_threshold_days or 7,
                "alert_level": sc.alert_level or "ok",
                "warning_threshold_hours": sc.warning_threshold_hours,
                "critical_threshold_hours": sc.critical_threshold_hours,
            }
        return result

    def get_freshness(self, db: Session) -> dict:
        """Return source freshness for metrics endpoint."""
        sources = db.query(SourceCoverage).all()
        result = {}
        for sc in sources:
            days_since_disclosure = None
            if sc.newest_disclosure_date:
                days_since_disclosure = (date.today() - sc.newest_disclosure_date).days
            days_since_transaction = None
            if sc.newest_transaction_date:
                days_since_transaction = (date.today() - sc.newest_transaction_date).days
            result[sc.source] = {
                "newest_disclosure_date": str(sc.newest_disclosure_date) if sc.newest_disclosure_date else None,
                "days_since_newest_disclosure": days_since_disclosure,
                "newest_transaction_date": str(sc.newest_transaction_date) if sc.newest_transaction_date else None,
                "days_since_newest_transaction": days_since_transaction,
                "is_stale": sc.is_stale,
                "alert_level": sc.alert_level or "ok",
            }
        return result
