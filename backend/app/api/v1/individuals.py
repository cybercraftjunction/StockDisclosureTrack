from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.individual import IndividualDetail, IndividualSummary
from app.schemas.trade import TradeFilter, TradeSummary
from app.schemas.common import PaginatedResponse
from app.services import individual_service, trade_service

router = APIRouter()


@router.get("", response_model=list[IndividualSummary])
def list_individuals(
    person_type: str | None = None,
    search: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return individual_service.list_individuals(db, person_type, search, limit)


@router.get("/{slug}", response_model=IndividualDetail)
def get_individual(slug: str, db: Session = Depends(get_db)):
    individual = individual_service.get_individual_by_slug(db, slug)
    if not individual:
        raise HTTPException(status_code=404, detail="Individual not found")
    return individual


@router.get("/{slug}/trades", response_model=PaginatedResponse[TradeSummary])
def get_individual_trades(
    slug: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    individual = individual_service.get_individual_by_slug(db, slug)
    if not individual:
        raise HTTPException(status_code=404, detail="Individual not found")
    filters = TradeFilter(individual_id=individual.id, page=page, page_size=page_size)
    items, total = trade_service.list_trades(db, filters)
    meta = trade_service.paginate_meta(total, page, page_size)
    return PaginatedResponse(items=items, **meta)
