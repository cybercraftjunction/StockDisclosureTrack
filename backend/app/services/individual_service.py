from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.entities import Individual, Trade
from app.schemas.individual import IndividualDetail, IndividualSummary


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

    return IndividualDetail(
        **IndividualSummary.model_validate(ind).model_dump(),
        bio=ind.bio,
        trade_count=trade_count,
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
