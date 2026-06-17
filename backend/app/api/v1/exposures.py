from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.analytics import HighConfidenceResponse
from app.services import analytics_service

router = APIRouter()


@router.get("/high-confidence", response_model=HighConfidenceResponse)
def high_confidence_exposures(
    limit: int = 20,
    db: Session = Depends(get_db),
):
    return analytics_service.build_high_confidence_exposures(db, limit=limit)
