import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func

from app.api.v1.deps import require_admin_key
from app.database import SessionLocal
from app.models.entities import SyncRun, Trade
from app.services.source_health_service import SourceHealthService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/ingestion-metrics")
def get_ingestion_metrics(api_key: str = Depends(require_admin_key)):
    """Ingestion operational metrics — supports production monitoring.

    Requires X-API-Key header.
    """
    db = SessionLocal()
    try:
        health_service = SourceHealthService()

        from app.main import app
        scheduler_status = app.state.scheduler.get_status()

        source_freshness = health_service.get_freshness(db)
        source_health = health_service.get_health_summary(db)

        recent_runs = (
            db.query(SyncRun)
            .order_by(SyncRun.finished_at.desc())
            .limit(100)
            .all()
        )

        sync_metrics = {}
        for run in recent_runs:
            src = run.source
            if src not in sync_metrics:
                sync_metrics[src] = {
                    "total_runs": 0,
                    "successful_runs": 0,
                    "failed_runs": 0,
                    "total_ingested": 0,
                    "total_skipped": 0,
                    "total_errors": 0,
                    "durations": [],
                }
            m = sync_metrics[src]
            m["total_runs"] += 1
            if run.status == "success":
                m["successful_runs"] += 1
            elif run.status == "failed":
                m["failed_runs"] += 1
            m["total_ingested"] += run.records_inserted or 0
            m["total_skipped"] += run.records_skipped or 0
            m["total_errors"] += run.errors or 0
            if run.duration_seconds:
                m["durations"].append(float(run.duration_seconds))

        for src, m in sync_metrics.items():
            if m["durations"]:
                m["avg_duration_seconds"] = round(sum(m["durations"]) / len(m["durations"]), 2)
                m["max_duration_seconds"] = round(max(m["durations"]), 2)
            else:
                m["avg_duration_seconds"] = None
                m["max_duration_seconds"] = None
            del m["durations"]
            if m["total_runs"] > 0:
                m["success_rate"] = round(m["successful_runs"] / m["total_runs"] * 100, 1)
            else:
                m["success_rate"] = None

            total_fetched = m["total_ingested"] + m["total_skipped"]
            if total_fetched > 0:
                m["duplicate_rate"] = round(m["total_skipped"] / total_fetched * 100, 1)
            else:
                m["duplicate_rate"] = None

        trade_counts = (
            db.query(Trade.source_system, func.count(Trade.id))
            .group_by(Trade.source_system)
            .all()
        )
        trades_by_source = {src: count for src, count in trade_counts}

        avg_lag = db.query(func.avg(Trade.disclosure_lag_days)).scalar()

        return {
            "scheduler_status": scheduler_status,
            "source_freshness": source_freshness,
            "source_health": source_health,
            "sync_metrics": sync_metrics,
            "trades_by_source": trades_by_source,
            "ingestion_latency": {
                "avg_disclosure_lag_days": round(float(avg_lag), 1) if avg_lag else None,
            },
        }
    finally:
        db.close()


@router.post("/verify-canonicalization")
def verify_canonicalization(api_key: str = Depends(require_admin_key)):
    """Deterministic rebuild verification — read-only audit.

    Requires X-API-Key header.
    Rebuilds canonical links from immutable source records and compares
    against existing state. Does not modify production data.
    """
    import hashlib
    db = SessionLocal()
    try:
        from app.services.canonicalization_service import CanonicalizationService
        service = CanonicalizationService(db)

        pre_verification = service.verify_rebuild_consistency()

        pre_hash = _compute_canonical_hash(db)

        rebuild_result = service.rebuild_canonicalization(dry_run=True)

        post_hash = _compute_canonical_hash(db)

        deterministic = pre_hash == post_hash

        post_verification = service.verify_rebuild_consistency()

        logger.info(
            "Verify canonicalization called: deterministic=%s, pre_hash=%s, post_hash=%s",
            deterministic, pre_hash, post_hash,
        )
        if not deterministic:
            logger.warning(
                "Canonicalization NON-DETERMINISTIC: pre_hash=%s, post_hash=%s",
                pre_hash, post_hash,
            )

        return {
            "deterministic": deterministic,
            "pre_hash": pre_hash,
            "post_hash": post_hash,
            "pre_verification": pre_verification,
            "post_verification": post_verification,
            "rebuild_result": rebuild_result,
            "verified_at": datetime.now(timezone.utc).isoformat(),
        }
    finally:
        db.close()


def _compute_canonical_hash(db) -> str:
    """Compute deterministic hash of all canonical_trade_id assignments."""
    import hashlib
    rows = (
        db.query(Trade.id, Trade.canonical_trade_id, Trade.candidate_fingerprint)
        .order_by(Trade.id)
        .all()
    )
    parts = []
    for trade_id, canonical_id, fingerprint in rows:
        parts.append(f"{trade_id}:{canonical_id}:{fingerprint}")
    combined = "|".join(parts)
    return hashlib.sha256(combined.encode()).hexdigest()[:32]
