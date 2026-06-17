from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.analytics import AnalyticsOverview, ConfidenceDistribution, LagDistribution
from app.services import analytics_service

router = APIRouter()


@router.get("/overview", response_model=AnalyticsOverview)
def analytics_overview(db: Session = Depends(get_db)):
    return analytics_service.build_analytics_overview(db)


@router.get("/confidence-distribution", response_model=ConfidenceDistribution)
def confidence_distribution(db: Session = Depends(get_db)):
    return analytics_service.build_confidence_distribution(db)


@router.get("/lag-distribution", response_model=LagDistribution)
def lag_distribution(db: Session = Depends(get_db)):
    return analytics_service.build_lag_distribution(db)
