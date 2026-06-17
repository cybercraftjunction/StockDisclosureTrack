"""
Cross-Source Matching Validation Script

Runs Pass 2 (relaxed fingerprint) to discover cross-source candidates,
classifies all candidates using enhanced scoring, and stores results
in cross_source_matches table.

NO auto-merge occurs — this is validation only.

Run with: python -m scripts.validate_cross_source_matches
"""

import sys
import json
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal
from app.models.entities import CrossSourceMatch, Trade
from app.services.matching_engine import (
    find_cross_source_candidates,
    classify_relaxed_match,
    load_authority_map,
    MatchConfidence,
)


def run_cross_source_validation(db=None) -> dict:
    """Run cross-source matching validation (no auto-merge).
    
    Returns stats dict with candidate counts and classification distribution.
    """
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True
    
    try:
        authority_map = load_authority_map(db)
        candidates = find_cross_source_candidates(db)
        
        stats = {
            'total_candidates': len(candidates),
            'exact_matches': 0,
            'probable_matches': 0,
            'ambiguous_matches': 0,
            'non_matches': 0,
            'pairs_stored': 0,
        }
        
        print(f"Found {len(candidates)} cross-source candidate groups")
        
        for candidate in candidates:
            trades = candidate['trades']
            
            # Compare all pairs within the group
            for i in range(len(trades)):
                for j in range(i + 1, len(trades)):
                    trade_a = trades[i]
                    trade_b = trades[j]
                    
                    # Skip if same source
                    if trade_a.source_system == trade_b.source_system:
                        continue
                    
                    result = classify_relaxed_match(trade_a, trade_b, authority_map)
                    
                    # Store in cross_source_matches table
                    match = CrossSourceMatch(
                        trade_a_id=trade_a.id,
                        trade_b_id=trade_b.id,
                        source_a=trade_a.source_system,
                        source_b=trade_b.source_system,
                        relaxed_fingerprint=candidate['relaxed_fp'],
                        match_score=result['score'],
                        classification=result['classification'].value,
                        signal_breakdown=json.dumps(result['breakdown']),
                        validation_status='pending_validation',
                        decision_reason=json.dumps({'method': 'automated_scoring'}),
                        reviewed_by=f'validation_run_{datetime.now().strftime("%Y%m%d")}',
                        review_timestamp=datetime.now(timezone.utc),
                    )
                    db.add(match)
                    stats['pairs_stored'] += 1
                    
                    # Update stats
                    if result['classification'] == MatchConfidence.EXACT_MATCH:
                        stats['exact_matches'] += 1
                    elif result['classification'] == MatchConfidence.PROBABLE_MATCH:
                        stats['probable_matches'] += 1
                    elif result['classification'] == MatchConfidence.AMBIGUOUS_MATCH:
                        stats['ambiguous_matches'] += 1
                    else:
                        stats['non_matches'] += 1
        
        db.commit()
        
        print(f"\nValidation Results:")
        print(f"  Total candidate groups: {stats['total_candidates']}")
        print(f"  Pairs stored: {stats['pairs_stored']}")
        print(f"  Exact matches: {stats['exact_matches']}")
        print(f"  Probable matches: {stats['probable_matches']}")
        print(f"  Ambiguous matches: {stats['ambiguous_matches']}")
        print(f"  Non-matches: {stats['non_matches']}")
        
        return stats
        
    finally:
        if close_db:
            db.close()


if __name__ == "__main__":
    print("=== Cross-Source Matching Validation ===\n")
    stats = run_cross_source_validation()
    print("\n=== Validation complete! ===")
