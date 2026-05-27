from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.analytics.portfolio import concentration_score, diversification_score, sector_exposure
from app.models.entities import Asset, Individual, PortfolioSnapshot, Sector, Trade
from app.schemas.individual import IndividualDetail, IndividualSummary, PortfolioHolding, SectorExposure


def list_individuals(
    db: Session,
    person_type: str | None = None,
    search: str | None = None,
    limit: int = 50,
) -> list[IndividualSummary]:
    q = db.query(Individual).options(joinedload(Individual.organization))
    if person_type:
        q = q.filter(Individual.person_type == person_type)
    if search:
        q = q.filter(Individual.full_name.ilike(f"%{search}%"))
    q = q.order_by(Individual.full_name).limit(limit)
    return [IndividualSummary.model_validate(i) for i in q.all()]


def get_individual_by_slug(db: Session, slug: str) -> IndividualDetail | None:
    ind = (
        db.query(Individual)
        .options(joinedload(Individual.organization))
        .filter(Individual.slug == slug)
        .first()
    )
    if not ind:
        return None

    trade_count = db.query(func.count(Trade.id)).filter(Trade.individual_id == ind.id).scalar() or 0

    latest_date = (
        db.query(func.max(PortfolioSnapshot.snapshot_date))
        .filter(PortfolioSnapshot.individual_id == ind.id)
        .scalar()
    )

    top_holdings: list[PortfolioHolding] = []
    weights: list[float] = []
    sector_rows: list[tuple[str, float]] = []

    if latest_date:
        snapshots = (
            db.query(PortfolioSnapshot, Asset, Sector)
            .join(Asset, PortfolioSnapshot.asset_id == Asset.id)
            .outerjoin(Sector, Asset.sector_id == Sector.id)
            .filter(
                PortfolioSnapshot.individual_id == ind.id,
                PortfolioSnapshot.snapshot_date == latest_date,
            )
            .order_by(PortfolioSnapshot.weight_pct.desc())
            .limit(10)
            .all()
        )
        for snap, asset, sector in snapshots:
            w = float(snap.weight_pct)
            weights.append(w)
            sector_name = sector.name if sector else "Unknown"
            sector_rows.append((sector_name, w))
            top_holdings.append(
                PortfolioHolding(
                    ticker=asset.ticker,
                    company_name=asset.company_name,
                    weight_pct=w,
                    sector=sector_name,
                )
            )

    exposure_data = sector_exposure(sector_rows)
    sector_exposure_list = [SectorExposure(**e) for e in exposure_data]

    conc = concentration_score(weights) if weights else None
    div = diversification_score(weights) if weights else None

    return IndividualDetail(
        **IndividualSummary.model_validate(ind).model_dump(),
        bio=ind.bio,
        top_holdings=top_holdings,
        sector_exposure=sector_exposure_list,
        trade_count=trade_count,
        concentration_score=conc,
        diversification_score=div,
        updated_at=ind.updated_at,
    )


def trending_individuals(db: Session, limit: int = 5) -> list[IndividualSummary]:
    """Individuals with most recent trade activity."""
    subq = (
        db.query(Trade.individual_id, func.max(Trade.disclosure_date).label("last_disclosure"))
        .group_by(Trade.individual_id)
        .subquery()
    )
    ids = (
        db.query(subq.c.individual_id)
        .order_by(subq.c.last_disclosure.desc())
        .limit(limit)
        .all()
    )
    id_list = [r[0] for r in ids]
    if not id_list:
        return []
    individuals = (
        db.query(Individual)
        .options(joinedload(Individual.organization))
        .filter(Individual.id.in_(id_list))
        .all()
    )
    order = {i: idx for idx, i in enumerate(id_list)}
    individuals.sort(key=lambda x: order.get(x.id, 999))
    return [IndividualSummary.model_validate(i) for i in individuals]
