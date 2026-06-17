"""
Cross-Source Validation Report Generator

Generates validation metrics from cross_source_matches table.
NO precision/recall estimates — only candidate coverage and classification distribution.

Run with: python -m scripts.generate_validation_report
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal
from app.models.entities import CrossSourceMatch


def generate_validation_report(db=None) -> dict:
    """Generate cross-source matching validation report.
    
    Returns report dict with candidate coverage and classification distribution.
    """
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True
    
    try:
        total = db.query(CrossSourceMatch).count()
        exact = db.query(CrossSourceMatch).filter(
            CrossSourceMatch.classification == 'exact_match'
        ).count()
        probable = db.query(CrossSourceMatch).filter(
            CrossSourceMatch.classification == 'probable_match'
        ).count()
        ambiguous = db.query(CrossSourceMatch).filter(
            CrossSourceMatch.classification == 'ambiguous_match'
        ).count()
        non_match = db.query(CrossSourceMatch).filter(
            CrossSourceMatch.classification == 'non_match'
        ).count()
        
        # Candidate coverage metrics
        candidate_coverage = total / 760 if total > 0 else 0  # 760 is known candidate count
        
        # Classification distribution
        classification_distribution = {
            'exact_match': exact,
            'probable_match': probable,
            'ambiguous_match': ambiguous,
            'non_match': non_match,
        }
        
        # Merge metrics (require human validation)
        merge_precision = "UNKNOWN"  # Requires: correct_merges / reviewed_merges
        merge_yield = total / 760 if total > 0 else 0  # merged_pairs / candidate_pairs
        
        report = {
            'cross_source_candidate_count': total,
            'candidate_coverage': candidate_coverage,
            'classification_distribution': classification_distribution,
            'merge_precision': merge_precision,  # UNKNOWN until human validation
            'merge_yield': merge_yield,
            'recall': "UNKNOWN",  # Requires ground truth
        }
        
        print("=== Cross-Source Validation Report ===\n")
        print(f"Total cross-source candidate pairs: {total}")
        print(f"Candidate coverage (vs 760 known): {candidate_coverage:.2%}")
        print(f"\nClassification Distribution:")
        print(f"  Exact matches: {exact}")
        print(f"  Probable matches: {probable}")
        print(f"  Ambiguous matches: {ambiguous}")
        print(f"  Non-matches: {non_match}")
        print(f"\nMerge Metrics:")
        print(f"  Merge precision: {merge_precision} (requires human validation)")
        print(f"  Merge yield: {merge_yield:.2%}")
        print(f"  Recall: {report['recall']} (requires ground truth)")
        
        return report
        
    finally:
        if close_db:
            db.close()


if __name__ == "__main__":
    report = generate_validation_report()
    print("\n=== Report generation complete! ===")
