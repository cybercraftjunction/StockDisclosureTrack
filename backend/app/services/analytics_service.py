from datetime import date, timedelta

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.analytics.lag import transparency_score_from_lag
from app.analytics.win_rate import win_rate
from app.models.entities import Asset, Individual, Sector, Trade, TradePerformance, TransactionType
from app.schemas.analytics import (
    AnalyticsOverview,
    LagAnalytics,
    LeaderboardEntry,
    SectorAnalytics,
    TransparencyRanking,
)


def build_analytics_overview(db: Session) -> AnalyticsOverview:
    total_trades = db.query(func.count(Trade.id)).scalar() or 0
    total_individuals = db.query(func.count(Individual.id)).scalar() or 0
    avg_lag = db.query(func.avg(Trade.disclosure_lag_days)).scalar() or 0.0

    since_7d = date.today() - timedelta(days=7)
    recent_7d = (
        db.query(func.count(Trade.id)).filter(Trade.disclosure_date >= since_7d).scalar() or 0
    )

    top_sector_row = (
        db.query(Sector.name, func.count(Trade.id).label("cnt"))
        .join(Asset, Trade.asset_id == Asset.id)
        .join(Sector, Asset.sector_id == Sector.id)
        .group_by(Sector.name)
        .order_by(func.count(Trade.id).desc())
        .first()
    )
    top_sector = top_sector_row[0] if top_sector_row else None

    return AnalyticsOverview(
        total_trades=total_trades,
        total_individuals=total_individuals,
        avg_disclosure_lag_days=round(float(avg_lag), 2),
        recent_trade_count_7d=recent_7d,
        top_sector=top_sector,
        performance_leaderboard=_performance_leaderboard(db),
        transparency_rankings=_transparency_rankings(db),
        sector_breakdown=_sector_breakdown(db),
        lag_summary=_lag_summary(db),
    )


def _performance_leaderboard(db: Session, limit: int = 10) -> list[LeaderboardEntry]:
    rows = (
        db.query(
            Individual.id,
            Individual.slug,
            Individual.full_name,
            Individual.person_type,
            func.avg(TradePerformance.return_30d).label("avg_return"),
        )
        .join(Trade, Trade.individual_id == Individual.id)
        .join(TradePerformance, TradePerformance.trade_id == Trade.id)
        .filter(TradePerformance.return_30d.isnot(None))
        .group_by(Individual.id)
        .order_by(func.avg(TradePerformance.return_30d).desc())
        .limit(limit)
        .all()
    )
    return [
        LeaderboardEntry(
            rank=i + 1,
            individual_id=r.id,
            slug=r.slug,
            full_name=r.full_name,
            person_type=r.person_type.value,
            metric_value=round(float(r.avg_return), 2),
            metric_label="Avg 30d Return %",
        )
        for i, r in enumerate(rows)
    ]


def _transparency_rankings(db: Session, limit: int = 10) -> list[TransparencyRanking]:
    individuals = (
        db.query(Individual)
        .filter(Individual.avg_disclosure_lag_days.isnot(None))
        .order_by(Individual.transparency_score.desc().nullslast())
        .limit(limit)
        .all()
    )
    return [
        TransparencyRanking(
            individual_id=i.id,
            slug=i.slug,
            full_name=i.full_name,
            transparency_score=float(i.transparency_score or 0),
            avg_lag_days=float(i.avg_disclosure_lag_days or 0),
            trade_count=db.query(func.count(Trade.id)).filter(Trade.individual_id == i.id).scalar()
            or 0,
        )
        for i in individuals
    ]


def _sector_breakdown(db: Session) -> list[SectorAnalytics]:
    rows = (
        db.query(
            Sector.name,
            func.count(Trade.id),
            func.coalesce(func.sum(Trade.estimated_value), 0),
            func.sum(case((Trade.transaction_type == TransactionType.buy, 1), else_=0)),
            func.sum(case((Trade.transaction_type == TransactionType.sell, 1), else_=0)),
        )
        .join(Asset, Trade.asset_id == Asset.id)
        .join(Sector, Asset.sector_id == Sector.id)
        .group_by(Sector.name)
        .all()
    )
    result = []
    for name, count, total_val, buys, sells in rows:
        avg_ret = (
            db.query(func.avg(TradePerformance.return_30d))
            .join(Trade, TradePerformance.trade_id == Trade.id)
            .join(Asset, Trade.asset_id == Asset.id)
            .join(Sector, Asset.sector_id == Sector.id)
            .filter(Sector.name == name)
            .scalar()
        )
        result.append(
            SectorAnalytics(
                sector=name,
                trade_count=count,
                total_estimated_value=float(total_val),
                buy_count=int(buys or 0),
                sell_count=int(sells or 0),
                avg_return_30d=round(float(avg_ret), 2) if avg_ret else None,
            )
        )
    return sorted(result, key=lambda x: x.trade_count, reverse=True)


def _lag_summary(db: Session, limit: int = 10) -> list[LagAnalytics]:
    rows = (
        db.query(
            Individual.id,
            Individual.slug,
            Individual.full_name,
            func.avg(Trade.disclosure_lag_days),
            func.min(Trade.disclosure_lag_days),
            func.max(Trade.disclosure_lag_days),
        )
        .join(Trade)
        .filter(Trade.disclosure_lag_days.isnot(None))
        .group_by(Individual.id)
        .order_by(func.avg(Trade.disclosure_lag_days))
        .limit(limit)
        .all()
    )
    out = []
    for r in rows:
        flat = [
            row[0]
            for row in db.query(Trade.disclosure_lag_days)
            .filter(Trade.individual_id == r.id, Trade.disclosure_lag_days.isnot(None))
            .all()
        ]
        median = sorted(flat)[len(flat) // 2] if flat else 0
        out.append(
            LagAnalytics(
                individual_id=r.id,
                slug=r.slug,
                full_name=r.full_name,
                avg_lag_days=round(float(r[3]), 2),
                min_lag_days=int(r[4] or 0),
                max_lag_days=int(r[5] or 0),
                median_lag_days=float(median),
            )
        )
    return out


def refresh_individual_metrics(db: Session, individual_id: int) -> None:
    ind = db.query(Individual).filter(Individual.id == individual_id).first()
    if not ind:
        return
    lags = [
        t.disclosure_lag_days
        for t in db.query(Trade).filter(
            Trade.individual_id == individual_id,
            Trade.disclosure_lag_days.isnot(None),
        ).all()
        if t.disclosure_lag_days is not None
    ]
    if lags:
        avg_lag = sum(lags) / len(lags)
        ind.avg_disclosure_lag_days = round(avg_lag, 2)
        ind.transparency_score = transparency_score_from_lag(avg_lag)

    flat_returns = [
        float(p.return_30d)
        for p in db.query(TradePerformance)
        .join(Trade)
        .filter(
            Trade.individual_id == individual_id,
            TradePerformance.return_30d.isnot(None),
        )
        .all()
    ]
    wr = win_rate(flat_returns)
    if wr is not None:
        ind.win_rate = wr
    db.commit()
