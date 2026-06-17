from pydantic import BaseModel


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
    transparency_rankings: list[TransparencyRanking]
    sector_breakdown: list[SectorAnalytics]
    lag_summary: list[LagAnalytics]


class HighConfidenceExposure(BaseModel):
    individual_id: int
    slug: str
    full_name: str
    ticker: str
    company_name: str
    confidence_score: int
    status: str
    last_activity: str | None
    buy_count: int
    sell_count: int


class HighConfidenceResponse(BaseModel):
    positions: list[HighConfidenceExposure]
    total_count: int


class ConfidenceBucket(BaseModel):
    range_label: str
    count: int


class ConfidenceDistribution(BaseModel):
    buckets: list[ConfidenceBucket]
    total_positions: int


class LagBucket(BaseModel):
    range_label: str
    count: int
    percentage: float


class LagDistribution(BaseModel):
    buckets: list[LagBucket]
    total_trades: int
