from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.v1.deps import require_admin_key
from app.database import get_db
from app.services.sync_service import LiveSyncService

router = APIRouter()


@router.post("/sync")
def trigger_sync(
    source: str = Query("capitol", pattern="^(capitol|house_disclosures|capitol_exposed|sec|all)$"),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
    _auth: None = Depends(require_admin_key),
):
    """Trigger live data sync (requires admin API key)."""
    sync = LiveSyncService(db)
    if source == "capitol":
        return sync.sync_capitol_trades(limit=limit)
    if source == "house_disclosures":
        return sync.sync_house_disclosures(limit=limit)
    if source == "capitol_exposed":
        return sync.sync_capitol_exposed(limit=limit)
    if source == "sec":
        return sync.sync_sec_insiders(limit_per_person=limit)
    results = []
    results.append(sync.sync_capitol_trades(limit=limit))
    results.append(sync.sync_house_disclosures(limit=limit))
    results.append(sync.sync_capitol_exposed(limit=limit))
    results.append(sync.sync_sec_insiders(limit_per_person=min(limit, 10)))
    return {"results": results}
