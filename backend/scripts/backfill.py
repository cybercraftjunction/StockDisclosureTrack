"""
Historical backfill command — imports entire disclosure history.

Supports checkpoint-based resume: if interrupted, re-running resumes
from the last successful page rather than starting over.

Examples:
  python -m scripts.backfill
  python -m scripts.backfill --source capitol --max-pages 500
  python -m scripts.backfill --source capitol --max-pages 100
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal
from app.backfill.backfill_service import BackfillService


def main():
    parser = argparse.ArgumentParser(description="Historical disclosure backfill")
    parser.add_argument(
        "--source",
        choices=["capitol"],
        default="capitol",
        help="Data source (default: capitol = CapitolTrades API)",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=500,
        help="Maximum pages to fetch (100 records/page, default: 500 = ~50K records)",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        service = BackfillService(db)
        if args.source == "capitol":
            result = service.backfill_capitol_trades(max_pages=args.max_pages)
        else:
            print(f"Source '{args.source}' not yet supported for backfill")
            sys.exit(1)

        print(f"\nBackfill result: {result}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
