import hashlib
import math
from datetime import date, timedelta

from sqlalchemy import asc, desc, func, or_
from sqlalchemy.orm import Session, joinedload

from app.models.entities import Asset, Individual, Sector, Trade, TradePerformance
from app.schemas.trade import TradeDetail, TradeFilter, TradeSummary


def _trade_to_summary(trade: Trade) -> TradeSummary:
    ind = trade.individual
    asset = trade.asset
    org_name = ind.organization.name if ind.organization else None
    sector_name = asset.sector.name if asset.sector else None
    return TradeSummary(
        id=trade.id,
        individual_name=ind.full_name,
        individual_slug=ind.slug,
        person_type=ind.person_type.value,
        title=ind.title,
        organization=org_name,
        ticker=asset.ticker,
        company_name=asset.company_name,
        sector=sector_name,
        market_cap_category=asset.market_cap_category.value if asset.market_cap_category else None,
        transaction_type=trade.transaction_type,
        amount_min=trade.amount_min,
        amount_max=trade.amount_max,
        estimated_value=trade.estimated_value,
        transaction_date=trade.transaction_date,
        disclosure_date=trade.disclosure_date,
        disclosure_lag_days=trade.disclosure_lag_days,
        source_url=trade.source_url,
    )


def list_trades(db: Session, filters: TradeFilter) -> tuple[list[TradeSummary], int]:
    q = (
        db.query(Trade)
        .join(Individual)
        .join(Asset)
        .outerjoin(Sector, Asset.sector_id == Sector.id)
        .options(
            joinedload(Trade.individual).joinedload(Individual.organization),
            joinedload(Trade.asset).joinedload(Asset.sector),
            joinedload(Trade.performance),
        )
    )

    if filters.search:
        term = f"%{filters.search}%"
        q = q.filter(
            or_(
                Individual.full_name.ilike(term),
                Asset.ticker.ilike(term),
                Asset.company_name.ilike(term),
            )
        )
    if filters.individual_id:
        q = q.filter(Trade.individual_id == filters.individual_id)
    if filters.ticker:
        q = q.filter(Asset.ticker == filters.ticker.upper())
    if filters.sector:
        q = q.filter(Sector.name.ilike(filters.sector))
    if filters.transaction_type:
        q = q.filter(Trade.transaction_type == filters.transaction_type)
    if filters.person_type:
        q = q.filter(Individual.person_type == filters.person_type)
    if filters.date_from:
        q = q.filter(Trade.disclosure_date >= filters.date_from)
    if filters.date_to:
        q = q.filter(Trade.disclosure_date <= filters.date_to)

    sort_map = {
        "disclosure_date": Trade.disclosure_date,
        "transaction_date": Trade.transaction_date,
        "estimated_value": Trade.estimated_value,
        "disclosure_lag_days": Trade.disclosure_lag_days,
    }
    sort_col = sort_map.get(filters.sort_by, Trade.disclosure_date)
    order_fn = desc if filters.sort_order == "desc" else asc
    q = q.order_by(order_fn(sort_col))

    total = q.count()
    offset = (filters.page - 1) * filters.page_size
    trades = q.offset(offset).limit(filters.page_size).all()
    return [_trade_to_summary(t) for t in trades], total


def get_trade(db: Session, trade_id: int) -> TradeDetail | None:
    trade = (
        db.query(Trade)
        .options(
            joinedload(Trade.individual).joinedload(Individual.organization),
            joinedload(Trade.asset).joinedload(Asset.sector),
            joinedload(Trade.performance),
        )
        .filter(Trade.id == trade_id)
        .first()
    )
    if not trade:
        return None
    summary = _trade_to_summary(trade)
    perf = trade.performance
    return TradeDetail(
        **summary.model_dump(),
        shares=trade.shares,
        is_anomaly=trade.is_anomaly,
        return_30d=perf.return_30d if perf else None,
        is_winner=perf.is_winner if perf else None,
    )


def paginate_meta(total: int, page: int, page_size: int) -> dict:
    pages = max(1, math.ceil(total / page_size)) if page_size else 1
    return {"total": total, "page": page, "page_size": page_size, "pages": pages}


def recent_trades(db: Session, limit: int = 10) -> list[TradeSummary]:
    """Fetch recent trades without running an unnecessary COUNT query."""
    q = (
        db.query(Trade)
        .join(Individual)
        .join(Asset)
        .options(
            joinedload(Trade.individual).joinedload(Individual.organization),
            joinedload(Trade.asset).joinedload(Asset.sector),
        )
        .order_by(desc(Trade.disclosure_date))
        .limit(limit)
    )
    trades = q.all()
    return [_trade_to_summary(t) for t in trades]


def largest_trades(db: Session, limit: int = 5) -> list[TradeSummary]:
    trades = (
        db.query(Trade)
        .join(Individual)
        .join(Asset)
        .options(
            joinedload(Trade.individual).joinedload(Individual.organization),
            joinedload(Trade.asset).joinedload(Asset.sector),
        )
        .filter(Trade.estimated_value.isnot(None))
        .order_by(desc(Trade.estimated_value))
        .limit(limit)
        .all()
    )
    return [_trade_to_summary(t) for t in trades]


def trades_last_n_days(db: Session, days: int = 7) -> int:
    since = date.today() - timedelta(days=days)
    return db.query(func.count(Trade.id)).filter(Trade.disclosure_date >= since).scalar() or 0


def make_source_hash(individual_id: int, ticker: str, tx_date: date, tx_type: str, amount_min) -> str:
    raw = f"{individual_id}:{ticker}:{tx_date}:{tx_type}:{amount_min}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def make_source_fingerprint(
    source_system: str,
    individual_slug: str,
    ticker: str,
    tx_date: date,
    tx_type: str,
    amount_min: int | None,
    filing_external_id: str | None = None,
) -> str:
    """Deterministic fingerprint for deduplication across sync runs.
    Uses source_system + filing_external_id when available for stable identity.
    Falls back to content-based hash for sources without stable IDs.
    """
    if filing_external_id:
        raw = f"{source_system}:{filing_external_id}:{ticker}:{tx_date}:{tx_type}:{amount_min}"
    else:
        raw = f"{source_system}:{individual_slug}:{ticker}:{tx_date}:{tx_type}:{amount_min}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]
