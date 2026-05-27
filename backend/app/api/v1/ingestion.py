from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.services.sync_service import LiveSyncService

router = APIRouter()


@router.post("/sync")
def trigger_sync(
    source: str = Query("house", pattern="^(house|senate|sec|all)$"),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Trigger live data sync (disable or protect in production)."""
    if settings.environment == "production" and not settings.allow_public_sync:
        raise HTTPException(status_code=403, detail="Public sync disabled in production")

    sync = LiveSyncService(db)
    if source == "house":
        return sync.sync_house(limit=limit)
    if source == "senate":
        return sync.sync_senate(limit=limit)
    if source == "sec":
        return sync.sync_sec_insiders(limit_per_person=limit)
    results = []
    results.append(sync.sync_house(limit=limit))
    results.append(sync.sync_senate(limit=limit))
    results.append(sync.sync_sec_insiders(limit_per_person=min(limit, 10)))
    return {"results": results}
