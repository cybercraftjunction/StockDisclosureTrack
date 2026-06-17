from fastapi import APIRouter, Depends
from sqlalchemy import func

from app.api.v1.deps import require_admin_key
from app.database import SessionLocal
from app.models.entities import (
    InferredPosition,
    SourceCoverage,
    SyncRun,
    Trade,
)

router = APIRouter()


@router.get("/system/data-health")
def data_health(api_key: str = Depends(require_admin_key)):
    """Admin data health endpoint — detailed pipeline health metrics.

    Requires X-API-Key header.
    Returns coverage, sync status, position stats, and recent failures.
    """
    db = SessionLocal()
    try:
        # Disclosure stats
        total_trades = db.query(func.count(Trade.id)).scalar() or 0
        earliest_trade = db.query(func.min(Trade.transaction_date)).scalar()
        latest_trade = db.query(func.max(Trade.transaction_date)).scalar()

        # Position stats
        total_positions = db.query(func.count(InferredPosition.id)).scalar() or 0
        active_positions = (
            db.query(func.count(InferredPosition.id))
            .filter(InferredPosition.status.in_(["VERY_LIKELY_ACTIVE", "LIKELY_ACTIVE"]))
            .scalar() or 0
        )
        exited_positions = (
            db.query(func.count(InferredPosition.id))
            .filter(InferredPosition.status.in_(["LIKELY_EXITED", "PRESUMED_EXITED"]))
            .scalar() or 0
        )

        # Last sync run
        last_sync = (
            db.query(SyncRun)
            .filter(SyncRun.status == "success")
            .order_by(SyncRun.finished_at.desc())
            .first()
        )

        # Recent failures (last 10)
        recent_failures = (
            db.query(SyncRun)
            .filter(SyncRun.status == "failed")
            .order_by(SyncRun.finished_at.desc())
            .limit(10)
            .all()
        )

        # Source coverage
        coverage_rows = db.query(SourceCoverage).all()
        sources = []
        for cov in coverage_rows:
            sources.append({
                "name": cov.source,
                "coverage_pct": float(cov.coverage_pct) if cov.coverage_pct else None,
                "total_available": cov.total_available,
                "total_stored": cov.total_stored,
                "earliest_stored": str(cov.earliest_stored) if cov.earliest_stored else None,
                "latest_stored": str(cov.latest_stored) if cov.latest_stored else None,
                "last_verified_at": cov.last_verified_at.isoformat() if cov.last_verified_at else None,
            })

        # Determine overall status
        status = "healthy"
        if total_trades == 0:
            status = "degraded"
        if recent_failures:
            status = "degraded"

        return {
            "status": status,
            "last_sync": last_sync.finished_at.isoformat() if last_sync and last_sync.finished_at else None,
            "disclosures": total_trades,
            "coverage_start": str(earliest_trade) if earliest_trade else None,
            "coverage_end": str(latest_trade) if latest_trade else None,
            "sources": sources,
            "positions": {
                "total": total_positions,
                "active": active_positions,
                "exited": exited_positions,
            },
            "recent_failures": [
                {
                    "run_type": f.run_type,
                    "source": f.source,
                    "finished_at": f.finished_at.isoformat() if f.finished_at else None,
                    "error_message": f.error_message,
                }
                for f in recent_failures
            ],
        }
    finally:
        db.close()
