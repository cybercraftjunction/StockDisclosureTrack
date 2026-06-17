"""
Coverage verification command — compares source API totals with local storage.

Determines per-source coverage metrics and identifies missing disclosures.

Examples:
  python -m scripts.verify_coverage
  python -m scripts.verify_coverage --source capitol_trades
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal
from app.backfill.coverage_validator import CoverageValidator


def main():
    parser = argparse.ArgumentParser(description="Verify disclosure coverage")
    parser.add_argument(
        "--source",
        choices=["capitol_trades"],
        default=None,
        help="Specific source to check (default: all sources)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output file for JSON report (optional)",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        validator = CoverageValidator(db)

        sources = [args.source] if args.source else ["capitol_trades"]
        results = {}

        print("\nCoverage Verification Report")
        print("=" * 65)
        print(f"{'Source':<20} {'Available':>10} {'Stored':>10} {'Coverage':>10} {'Status':>10}")
        print("-" * 65)

        for source in sources:
            result = validator.compute_coverage(source)
            results[source] = result

            available = result["total_available"] or "N/A"
            stored = result["total_stored"]
            coverage = f"{result['coverage_pct']}%" if result["coverage_pct"] is not None else "N/A"

            if result["coverage_pct"] is not None:
                if result["coverage_pct"] >= 99:
                    status = "OK"
                elif result["coverage_pct"] >= 90:
                    status = "GAPS"
                else:
                    status = "LOW"
            else:
                status = "UNKNOWN"

            print(
                f"{source:<20} {str(available):>10} {stored:>10} {coverage:>10} {status:>10}"
            )

        print("-" * 65)

        # Save to source_coverage table
        for source in sources:
            validator.save_coverage(source)
            print(f"\nSaved coverage for {source} to source_coverage table")

        # Print date range info
        print("\nDate Range Analysis:")
        for source in sources:
            db_cov = validator.get_db_coverage(source)
            if db_cov["earliest_stored"]:
                print(f"  {source}: {db_cov['earliest_stored']} to {db_cov['latest_stored']}")
            else:
                print(f"  {source}: No data stored")

        # Write JSON report if requested
        if args.output:
            report = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "sources": results,
            }
            with open(args.output, "w") as f:
                json.dump(report, f, indent=2, default=str)
            print(f"\nReport written to: {args.output}")

        print()

    finally:
        db.close()


if __name__ == "__main__":
    main()
