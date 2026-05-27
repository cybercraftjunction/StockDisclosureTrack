"""
Sync live disclosure data into the database.

Examples:
  python -m scripts.sync_live --source house --limit 100
  python -m scripts.sync_live --source senate --limit 50
  python -m scripts.sync_live --source sec --limit 5
  python -m scripts.sync_live --source all --limit 100
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal
from app.services.sync_service import LiveSyncService


def main():
    parser = argparse.ArgumentParser(description="Sync live disclosure data")
    parser.add_argument(
        "--source",
        choices=["house", "senate", "sec", "all"],
        default="house",
        help="Data source (default: house = House Stock Watcher JSON)",
    )
    parser.add_argument("--limit", type=int, default=100, help="Max records per source")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        sync = LiveSyncService(db)
        results = []
        if args.source in ("house", "all"):
            print("Syncing House Stock Watcher...")
            results.append(sync.sync_house(limit=args.limit))
        if args.source in ("senate", "all"):
            print("Syncing Senate Stock Watcher...")
            results.append(sync.sync_senate(limit=args.limit))
        if args.source in ("sec", "all"):
            print("Syncing SEC EDGAR Form 4...")
            results.append(sync.sync_sec_insiders(limit_per_person=args.limit))
        for r in results:
            print(r)
    finally:
        db.close()


if __name__ == "__main__":
    main()
