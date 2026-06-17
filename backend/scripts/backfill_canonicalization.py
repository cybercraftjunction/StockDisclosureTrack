"""
Backfill canonicalization for existing trades.

Computes candidate_fingerprint for all trades, groups by fingerprint,
and assigns canonical representatives.

Run with: python -m scripts.backfill_canonicalization
"""
import sys
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal, engine
from app.models.entities import Trade, SourceAuthority
from app.services.matching_engine import (
    make_candidate_fingerprint,
    load_authority_map,
    select_canonical_representative,
)


def backfill_canonicalization():
    """Backfill canonicalization for all existing trades."""
    print("=== Canonicalization Backfill ===\n")

    db = SessionLocal()
    try:
        # Step 1: Compute candidate fingerprints
        print("Step 1: Computing candidate fingerprints...")
        trades = db.query(Trade).all()
        updated = 0
        for trade in trades:
            if trade.politician_slug and trade.asset:
                fp = make_candidate_fingerprint(
                    individual_slug=trade.politician_slug,
                    ticker=trade.asset.ticker,
                    tx_date=trade.transaction_date,
                    tx_type=trade.transaction_type.value,
                    amount_min=trade.amount_min,
                )
                trade.candidate_fingerprint = fp
                updated += 1
        db.flush()
        print(f"  Computed fingerprints for {updated}/{len(trades)} trades")

        # Step 2: Group by candidate_fingerprint
        print("\nStep 2: Grouping trades by candidate fingerprint...")
        groups = defaultdict(list)
        for trade in trades:
            if trade.candidate_fingerprint:
                key = (trade.candidate_fingerprint, trade.individual_id)
                groups[key].append(trade)
        print(f"  Found {len(groups)} candidate groups")

        # Step 3: Assign canonical representatives
        print("\nStep 3: Assigning canonical representatives...")
        authority_map = load_authority_map(db)
        if not authority_map:
            print("  WARNING: No source_authority data found. Using default ranks.")
            authority_map = {"capitol_trades": 50, "house_disclosure": 100, "sec_edgar": 25}

        merged = 0
        canonical_count = 0
        collision_groups = 0

        for key, group in groups.items():
            if len(group) == 1:
                group[0].canonical_trade_id = None
                canonical_count += 1
            else:
                collision_groups += 1
                canonical = select_canonical_representative(group, authority_map)
                canonical.canonical_trade_id = None
                for trade in group:
                    if trade.id != canonical.id:
                        trade.canonical_trade_id = canonical.id
                        merged += 1
                canonical_count += 1

        db.flush()
        print(f"  Canonical rows: {canonical_count}")
        print(f"  Merged source rows: {merged}")
        print(f"  Collision groups: {collision_groups}")

        # Step 4: Verify results
        print("\nStep 4: Verifying results...")
        total_trades = db.query(Trade).count()
        canonical_trades = db.query(Trade).filter(Trade.canonical_trade_id.is_(None)).count()
        source_trades = db.query(Trade).filter(Trade.canonical_trade_id.isnot(None)).count()

        print(f"  Total trades: {total_trades}")
        print(f"  Canonical rows: {canonical_trades}")
        print(f"  Source-linked rows: {source_trades}")
        print(f"  Verification: {canonical_trades + source_trades == total_trades}")

        # Step 5: Show collision details
        if collision_groups > 0:
            print("\nStep 5: Collision group details...")
            for key, group in groups.items():
                if len(group) > 1:
                    canonical = [t for t in group if t.canonical_trade_id is None][0]
                    sources = [t.source_system for t in group]
                    print(
                        f"  {canonical.politician_slug}/{canonical.asset.ticker} "
                        f"on {canonical.transaction_date}: "
                        f"{len(group)} trades from {sources}"
                    )

        # Commit
        db.commit()
        print("\n=== Backfill complete! ===")

        return {
            "total": total_trades,
            "canonical": canonical_trades,
            "merged": merged,
            "collision_groups": collision_groups,
        }

    except Exception as e:
        db.rollback()
        print(f"\nError: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    backfill_canonicalization()
