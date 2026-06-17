"""Politician position inference endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.deps import require_admin_key
from app.database import get_db
from app.models.entities import Individual
from app.services.position_inference_engine import PositionInferenceEngine

router = APIRouter()


@router.get("/{slug}/positions")
def get_politician_positions(slug: str, db: Session = Depends(get_db)):
    """List inferred positions for a politician."""
    individual = db.query(Individual).filter(Individual.slug == slug).first()
    if not individual:
        raise HTTPException(status_code=404, detail="Individual not found")

    engine = PositionInferenceEngine(db)
    positions = engine.get_positions(individual.id)

    return {
        "slug": slug,
        "positions": [
            {
                "ticker": p.ticker,
                "company_name": p.company_name,
                "status": p.status,
                "confidence": p.confidence_score,
                "last_activity": p.last_seen.isoformat() if p.last_seen else None,
                "buy_count": p.buy_count,
                "sell_count": p.sell_count,
            }
            for p in positions
        ],
    }


@router.get("/{slug}/positions/{ticker}")
def get_politician_position_detail(
    slug: str, ticker: str, db: Session = Depends(get_db)
):
    """Get detailed position with evidence and explanation."""
    individual = db.query(Individual).filter(Individual.slug == slug).first()
    if not individual:
        raise HTTPException(status_code=404, detail="Individual not found")

    engine = PositionInferenceEngine(db)
    result = engine.get_positions_with_evidence(individual.id, ticker.upper())
    if not result:
        raise HTTPException(status_code=404, detail="Position not found")

    return result


@router.post("/{slug}/positions/rebuild")
def rebuild_politician_positions(
    slug: str,
    db: Session = Depends(get_db),
    _auth: None = Depends(require_admin_key),
):
    """Rebuild all inferred positions for a politician from scratch."""
    individual = db.query(Individual).filter(Individual.slug == slug).first()
    if not individual:
        raise HTTPException(status_code=404, detail="Individual not found")

    engine = PositionInferenceEngine(db)
    positions = engine.infer_all_positions(individual.id)

    avg_conf = (
        round(sum(p.confidence_score for p in positions) / len(positions), 1)
        if positions
        else 0
    )

    return {
        "slug": slug,
        "status": "completed",
        "positions_detected": len(positions),
        "avg_confidence": avg_conf,
    }
