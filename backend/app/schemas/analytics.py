from decimal import Decimal

from pydantic import BaseModel


class LeaderboardEntry(BaseModel):
    rank: int
    individual_id: int
    slug: str
    full_name: str
    person_type: str
    metric_value: float
    metric_label: str


class TransparencyRanking(BaseModel):
    individual_id: int
    slug: str
    full_name: str
    transparency_score: float
    avg_lag_days: float
    trade_count: int


class SectorAnalytics(BaseModel):
    sector: str
    trade_count: int
    total_estimated_value: float
    buy_count: int
    sell_count: int
    avg_return_30d: float | None


class LagAnalytics(BaseModel):
    individual_id: int
    slug: str
    full_name: str
    avg_lag_days: float
    min_lag_days: int
    max_lag_days: int
    median_lag_days: float


class AnalyticsOverview(BaseModel):
    total_trades: int
    total_individuals: int
    avg_disclosure_lag_days: float
    recent_trade_count_7d: int
    top_sector: str | None
    performance_leaderboard: list[LeaderboardEntry]
    transparency_rankings: list[TransparencyRanking]
    sector_breakdown: list[SectorAnalytics]
    lag_summary: list[LagAnalytics]
