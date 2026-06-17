"""
Alerting service — structured logging + optional webhook notifications.

STATUS: Intentionally retained for future implementation.
This module is not currently imported by any production code.
It will be wired into the ingestion pipeline when webhook alerting is needed.

All sync, coverage, and rebuild failures are logged at ERROR level.
If ALERT_WEBHOOK_URL is configured, alerts are also sent to the webhook.
"""

import logging
from datetime import datetime, timezone

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class AlertService:
    """Sends alerts via logging and optional webhook."""

    def __init__(self, webhook_url: str | None = None):
        self.webhook_url = webhook_url or settings.alert_webhook_url or None

    def alert(self, severity: str, source: str, message: str, details: dict | None = None):
        """Log alert and optionally send to webhook.

        Args:
            severity: 'error', 'warning', 'info'
            source: Component that generated the alert (e.g., 'sync', 'backfill')
            message: Human-readable alert message
            details: Optional dict with additional context
        """
        log_msg = f"[{severity.upper()}] {source}: {message}"
        if details:
            log_msg += f" | {details}"

        if severity == "error":
            logger.error(log_msg)
        elif severity == "warning":
            logger.warning(log_msg)
        else:
            logger.info(log_msg)

        if self.webhook_url:
            self._send_webhook(severity, source, message, details)

    def _send_webhook(self, severity: str, source: str, message: str, details: dict | None):
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "severity": severity,
            "source": source,
            "message": message,
            "details": details or {},
        }
        try:
            with httpx.Client(timeout=10) as client:
                resp = client.post(self.webhook_url, json=payload)
                resp.raise_for_status()
                logger.debug("Webhook alert sent: %s", resp.status_code)
        except Exception as e:
            logger.warning("Webhook alert failed: %s", e)

    def sync_failure(self, source: str, error: str):
        self.alert("error", "sync", f"Sync failed for {source}: {error}", {"source": source, "error": error})

    def sync_no_records(self, source: str):
        self.alert("warning", "sync", f"Sync completed with 0 imports for {source}", {"source": source})

    def coverage_decreased(self, source: str, old_pct: float, new_pct: float):
        self.alert("warning", "coverage", f"Coverage dropped from {old_pct}% to {new_pct}% for {source}",
                    {"source": source, "old_pct": old_pct, "new_pct": new_pct})

    def source_unavailable(self, source: str, status_code: int | None = None):
        self.alert("error", "source", f"Source {source} unreachable",
                    {"source": source, "status_code": status_code})

    def rebuild_failure(self, error: str):
        self.alert("error", "rebuild", f"Rebuild failed: {error}", {"error": error})

    def checkpoint_failure(self, source: str, error: str):
        self.alert("error", "checkpoint", f"Checkpoint save failed for {source}: {error}",
                    {"source": source, "error": error})


# Singleton instance
alert_service = AlertService()
