from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import individual_service, trade_service

router = APIRouter()


@router.get("/overview")
def market_overview(db: Session = Depends(get_db)):
    return {
        "recent_trades": trade_service.recent_trades(db, limit=10),
        "largest_trades": trade_service.largest_trades(db, limit=5),
        "trending_individuals": individual_service.trending_individuals(db, limit=5),
        "trades_last_7_days": trade_service.trades_last_n_days(db, 7),
    }
