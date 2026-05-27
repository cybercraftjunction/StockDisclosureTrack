from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import TransactionType
from app.schemas.common import PaginatedResponse
from app.schemas.trade import TradeDetail, TradeFilter, TradeSummary
from app.services import trade_service

router = APIRouter()


@router.get("", response_model=PaginatedResponse[TradeSummary])
def list_trades(
    search: str | None = None,
    individual_id: int | None = None,
    ticker: str | None = None,
    sector: str | None = None,
    transaction_type: TransactionType | None = None,
    person_type: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    sort_by: str = "disclosure_date",
    sort_order: str = "desc",
    db: Session = Depends(get_db),
):
    from datetime import date as date_type

    filters = TradeFilter(
        search=search,
        individual_id=individual_id,
        ticker=ticker,
        sector=sector,
        transaction_type=transaction_type,
        person_type=person_type,
        date_from=date_type.fromisoformat(date_from) if date_from else None,
        date_to=date_type.fromisoformat(date_to) if date_to else None,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    items, total = trade_service.list_trades(db, filters)
    meta = trade_service.paginate_meta(total, page, page_size)
    return PaginatedResponse(items=items, **meta)


@router.get("/{trade_id}", response_model=TradeDetail)
def get_trade(trade_id: int, db: Session = Depends(get_db)):
    trade = trade_service.get_trade(db, trade_id)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    return trade
