from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.entities import TransactionType


class TradeFilter(BaseModel):
    search: str | None = None
    individual_id: int | None = None
    ticker: str | None = None
    sector: str | None = None
    transaction_type: TransactionType | None = None
    person_type: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=25, ge=1, le=100)
    sort_by: str = "disclosure_date"
    sort_order: str = "desc"


class TradeSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    individual_name: str
    individual_slug: str
    person_type: str
    title: str | None
    organization: str | None
    ticker: str
    company_name: str
    sector: str | None
    market_cap_category: str | None
    transaction_type: TransactionType
    amount_min: Decimal | None
    amount_max: Decimal | None
    estimated_value: Decimal | None
    transaction_date: date
    disclosure_date: date
    disclosure_lag_days: int | None
    source_url: str | None


class TradeDetail(TradeSummary):
    shares: Decimal | None
    is_anomaly: bool
    return_30d: Decimal | None = None
    is_winner: bool | None = None


class TradeCreate(BaseModel):
    individual_slug: str
    ticker: str
    company_name: str
    transaction_type: TransactionType
    transaction_date: date
    disclosure_date: date
    amount_min: Decimal | None = None
    amount_max: Decimal | None = None
    estimated_value: Decimal | None = None
    source_url: str | None = None
    sector_name: str | None = None
