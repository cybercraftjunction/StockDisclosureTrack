"""Rebuild canonicalization and verify consistency.

This script rebuilds all canonical links from scratch and verifies consistency.
It can be run as a CLI tool or imported as a module.

Usage:
    python -m scripts.verify_rebuild [--dry-run]
"""

import hashlib
import logging
import sys

from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import engine
from app.models.entities import Trade
from app.services.canonicalization_service import CanonicalizationService

logger = logging.getLogger(__name__)


def compute_canonical_hash(db) -> str:
    """Compute deterministic hash of all canonical_trade_id assignments."""
    rows = (
        db.query(Trade.id, Trade.canonical_trade_id, Trade.candidate_fingerprint)
        .order_by(Trade.id)
        .all()
    )
    parts = []
    for trade_id, canonical_id, fingerprint in rows:
        parts.append(f"{trade_id}:{canonical_id}:{fingerprint}")
    combined = "|".join(parts)
    return hashlib.sha256(combined.encode()).hexdigest()[:32]


def verify_rebuild(dry_run: bool = False) -> dict:
    """Rebuild canonicalization and verify consistency.

    Args:
        dry_run: If True, don't actually rebuild, just verify current state

    Returns:
        dict with verification results
    """
    Session = sessionmaker(bind=engine)
    db = Session()

    try:
        service = CanonicalizationService(db)

        logger.info("Step 1: Computing pre-rebuild hash...")
        pre_hash = compute_canonical_hash(db)
        logger.info("  Hash: %s", pre_hash)

        logger.info("Step 2: Verifying current canonical state...")
        pre_verification = service.verify_rebuild_consistency()
        logger.info("  Valid: %s", pre_verification['valid'])
        if not pre_verification['valid']:
            logger.warning("  Issues: %s", pre_verification['issues'])

        logger.info("Step 3: Rebuilding canonicalization (dry_run=%s)...", dry_run)
        rebuild_result = service.rebuild_canonicalization(dry_run=dry_run)
        logger.info("  Fingerprint groups: %d", rebuild_result['fingerprint_groups'])
        logger.info("  Rebuilt: %d", rebuild_result['rebuilt'])
        logger.info("  Skipped: %d", rebuild_result['skipped'])
        if rebuild_result['errors']:
            logger.error("  Errors: %s", rebuild_result['errors'])

        logger.info("Step 4: Computing post-rebuild hash...")
        post_hash = compute_canonical_hash(db)
        logger.info("  Hash: %s", post_hash)

        logger.info("Step 5: Verifying post-rebuild canonical state...")
        post_verification = service.verify_rebuild_consistency()
        logger.info("  Valid: %s", post_verification['valid'])
        if not post_verification['valid']:
            logger.warning("  Issues: %s", post_verification['issues'])

        deterministic = pre_hash == post_hash
        logger.info("Step 6: Deterministic check...")
        logger.info("  Hashes match: %s", deterministic)
        logger.info("  Pre:  %s", pre_hash)
        logger.info("  Post: %s", post_hash)

        if pre_verification['valid'] and post_verification['valid']:
            logger.info("  Both states are valid")
        elif not pre_verification['valid'] and post_verification['valid']:
            logger.info("  Rebuild fixed issues")
        elif pre_verification['valid'] and not post_verification['valid']:
            logger.warning("  Rebuild introduced issues")
        else:
            logger.warning("  Both states have issues")

        return {
            'pre_verification': pre_verification,
            'rebuild_result': rebuild_result,
            'post_verification': post_verification,
            'pre_hash': pre_hash,
            'post_hash': post_hash,
            'deterministic': deterministic,
            'dry_run': dry_run,
        }

    finally:
        db.close()


def main():
    """Main entry point for CLI."""
    import argparse
    parser = argparse.ArgumentParser(
        description='Rebuild canonicalization and verify consistency'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Rebuild in dry-run mode (no actual changes)'
    )

    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

    logger.info("=== Rebuild and Verify Canonicalization ===")
    logger.info("Mode: %s", "Dry Run" if args.dry_run else "Live")

    result = verify_rebuild(dry_run=args.dry_run)

    logger.info("=== Rebuild and Verify Complete! ===")

    if not result['post_verification']['valid']:
        sys.exit(1)


if __name__ == "__main__":
    main()
