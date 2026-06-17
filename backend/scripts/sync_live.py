"""
Sync live disclosure data into the database.

Examples:
  python -m scripts.sync_live --source capitol --limit 100
  python -m scripts.sync_live --source capitol --incremental
  python -m scripts.sync_live --source house --limit 100
  python -m scripts.sync_live --source house_disclosures --limit 50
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
        choices=["capitol", "house_disclosures", "capitol_exposed", "sec", "all"],
        default="capitol",
        help="Data source (default: capitol = CapitolTrades API)",
    )
    parser.add_argument("--limit", type=int, default=10000, help="Max records per source")
    parser.add_argument("--lookback-days", type=int, default=90, help="Days to look back for house_disclosures")
    parser.add_argument(
        "--member-slugs",
        nargs="*",
        default=None,
        help="Specific member slugs to fetch for capitol_exposed (e.g., jefferson-shreve josh-gottheimer)",
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="Incremental sync — fetches all pages, skips already-ingested records",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=50,
        help="Max pages for incremental sync (100 records/page, default: 50)",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        sync = LiveSyncService(db)

        if args.incremental and args.source in ("capitol", "all"):
            print("Running incremental sync for CapitolTrades...")
            result = sync.sync_capitol_trades_incremental(max_pages=args.max_pages)
            print(result)
        elif args.source == "capitol_exposed" and args.member_slugs:
            print(f"Syncing CapitolExposed for members: {', '.join(args.member_slugs)}...")
            result = sync.sync_capitol_exposed(limit=args.limit, member_slugs=args.member_slugs)
            print(result)
        else:
            results = []
            if args.source in ("capitol", "all"):
                print("Syncing CapitolTrades API...")
                results.append(sync.sync_capitol_trades(limit=args.limit))
            if args.source in ("house_disclosures", "all"):
                print("Syncing House Clerk disclosures...")
                results.append(sync.sync_house_disclosures(limit=args.limit, lookback_days=args.lookback_days))
            if args.source in ("sec", "all"):
                print("Syncing SEC EDGAR Form 4...")
                results.append(sync.sync_sec_insiders(limit_per_person=args.limit))
            if args.source in ("capitol_exposed", "all"):
                print("Syncing CapitolExposed API...")
                results.append(sync.sync_capitol_exposed(limit=args.limit, member_slugs=args.member_slugs))
            for r in results:
                print(r)
    finally:
        db.close()


if __name__ == "__main__":
    main()
