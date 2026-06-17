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
    organization: OrganizationBrief | None = None


class IndividualDetail(IndividualSummary):
    bio: str | None
    trade_count: int = 0
    updated_at: datetime | None = None
