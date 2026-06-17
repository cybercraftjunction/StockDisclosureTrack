"""
Full inference rebuild — rebuilds positions and analytics from disclosure history.

Deletes all evidence and inferred positions, then regenerates everything
from trade records. Also refreshes individual analytics metrics.

The platform must always be recoverable from disclosures alone.

Examples:
  python -m scripts.rebuild_inference
  python -m scripts.rebuild_inference --politician nancy-pelosi
"""
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal
from app.models.entities import Individual, SyncRun
from app.services.position_inference_engine import PositionInferenceEngine
from app.services.analytics_service import refresh_individual_metrics


def main():
    parser = argparse.ArgumentParser(description="Full inference rebuild from disclosures")
    parser.add_argument(
        "--politician",
        type=str,
        default=None,
        help="Rebuild for a specific politician slug (default: all)",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        run = SyncRun(
            run_type="rebuild",
            source="all",
            started_at=datetime.now(timezone.utc),
            status="running",
        )
        db.add(run)
        db.commit()

        engine = PositionInferenceEngine(db)

        if args.politician:
            ind = db.query(Individual).filter(Individual.slug == args.politician).first()
            if not ind:
                print(f"Politician '{args.politician}' not found")
                sys.exit(1)
            individuals = [ind]
        else:
            individuals = db.query(Individual).all()

        print(f"Rebuilding inference for {len(individuals)} politicians...")
        total_positions = 0
        errors = 0

        for i, ind in enumerate(individuals, 1):
            try:
                positions = engine.infer_all_positions(ind.id)
                total_positions += len(positions)
                refresh_individual_metrics(db, ind.id)
                print(f"  [{i}/{len(individuals)}] {ind.slug}: {len(positions)} positions")
            except Exception as e:
                print(f"  [{i}/{len(individuals)}] {ind.slug}: ERROR - {e}")
                errors += 1

        db.commit()

        run.finished_at = datetime.now(timezone.utc)
        run.records_found = len(individuals)
        run.records_inserted = total_positions
        run.errors = errors
        run.status = "success" if errors == 0 else "partial"
        if run.started_at:
            started = run.started_at
            if started.tzinfo is None:
                started = started.replace(tzinfo=timezone.utc)
            run.duration_seconds = (run.finished_at - started).total_seconds()
        db.commit()

        print(f"\nRebuild complete: {total_positions} positions rebuilt, {errors} errors")
    finally:
        db.close()


if __name__ == "__main__":
    main()
