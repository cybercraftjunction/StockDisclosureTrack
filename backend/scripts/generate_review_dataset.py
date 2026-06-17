"""
Cross-Source Review Dataset Generator

Generates human-review dataset from PROBABLE_MATCH records for manual precision measurement.

Run with: python -m scripts.generate_review_dataset
"""

import sys
import json
import random
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal
from app.models.entities import CrossSourceMatch


def generate_review_dataset(db=None, sample_size: int = 200, output_file: str = None) -> list[dict]:
    """Generate human-review dataset from PROBABLE_MATCH records.
    
    Args:
        db: Database session (optional)
        sample_size: Number of records to sample for review
        output_file: Output file path (optional)
    
    Returns:
        List of review records
    """
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True
    
    try:
        probable_matches = db.query(CrossSourceMatch).filter(
            CrossSourceMatch.classification == 'probable_match'
        ).all()
        
        if not probable_matches:
            print("No PROBABLE_MATCH records found. Run validation first.")
            return []
        
        # Random sample
        sample = random.sample(probable_matches, min(sample_size, len(probable_matches)))
        
        review_data = []
        for match in sample:
            trade_a = match.trade_a
            trade_b = match.trade_b
            
            # Parse signal breakdown
            breakdown = {}
            if match.signal_breakdown:
                try:
                    breakdown = json.loads(match.signal_breakdown)
                except json.JSONDecodeError:
                    pass
            
            review_data.append({
                'match_id': match.id,
                'politician': trade_a.politician_slug,
                'ticker': trade_a.asset.ticker if trade_a.asset else None,
                'transaction_date': str(trade_a.transaction_date),
                'transaction_type': trade_a.transaction_type,
                'source_a': trade_a.source_system,
                'source_b': trade_b.source_system,
                'amount_a': f"${trade_a.amount_min}-${trade_a.amount_max}",
                'amount_b': f"${trade_b.amount_min}-${trade_b.amount_max}",
                'source_url_a': trade_a.source_url,
                'source_url_b': trade_b.source_url,
                'match_score': match.match_score,
                'signal_breakdown': breakdown,
                'review_status': 'pending',
                'reviewer_correct': None,
                'reviewer_notes': None,
            })
        
        # Export to file if specified
        if output_file:
            with open(output_file, 'w') as f:
                json.dump(review_data, f, indent=2)
            print(f"Exported {len(review_data)} records to {output_file}")
        
        print(f"Generated {len(review_data)} review records from {len(probable_matches)} PROBABLE_MATCH records")
        
        return review_data
        
    finally:
        if close_db:
            db.close()


if __name__ == "__main__":
    output_path = Path(__file__).resolve().parents[1] / "review_dataset.json"
    review_data = generate_review_dataset(output_file=str(output_path))
    print("\n=== Review dataset generation complete! ===")
