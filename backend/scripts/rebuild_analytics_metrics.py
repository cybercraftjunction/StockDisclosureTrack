"""
Rebuild denormalized analytics metrics for all individuals.

Refreshes avg_disclosure_lag_days and transparency_score
on every Individual record from current trade data.

Use after:
- Initial data load or migration
- Changes to lag transparency_score formula
- Fixing data quality issues in denormalized fields

Run with: python -m scripts.rebuild_analytics_metrics
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal
from app.models.entities import Individual
from app.services.analytics_service import refresh_individual_metrics


def main():
    db = SessionLocal()
    try:
        individuals = db.query(Individual).all()
        print(f"Rebuilding analytics metrics for {len(individuals)} individuals...")

        for i, ind in enumerate(individuals, 1):
            refresh_individual_metrics(db, ind.id)
            print(f"  [{i}/{len(individuals)}] {ind.slug}")

        print(f"\nDone. Metrics refreshed for {len(individuals)} individuals.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
