from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.models.entities import PersonType


class OrganizationBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    org_type: str


class IndividualSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    full_name: str
    person_type: PersonType
    title: str | None
    party: str | None
    state: str | None
    transparency_score: Decimal | None
    avg_disclosure_lag_days: Decimal | None
    win_rate: Decimal | None
    organization: OrganizationBrief | None = None


class SectorExposure(BaseModel):
    sector: str
    weight_pct: float
    trade_count: int


class PortfolioHolding(BaseModel):
    ticker: str
    company_name: str
    weight_pct: float
    sector: str | None


class IndividualDetail(IndividualSummary):
    bio: str | None
    top_holdings: list[PortfolioHolding] = []
    sector_exposure: list[SectorExposure] = []
    trade_count: int = 0
    concentration_score: float | None = None
    diversification_score: float | None = None
    updated_at: datetime | None = None
