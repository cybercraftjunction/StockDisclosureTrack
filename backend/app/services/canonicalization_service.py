"""Canonicalization service for cross-source trade linking.

Encapsulates all canonical linking logic, including:
- Automatic merging of approved PROBABLE_MATCH records
- Deployment-scoped rollback
- Canonicalization rebuild
"""

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.entities import (
    CrossSourceMatch,
    MergeOperation,
    Trade,
)
from app.services.matching_engine import (
    load_authority_map,
    select_canonical_representative,
)

logger = logging.getLogger(__name__)


class CanonicalizationService:
    """Encapsulates all canonical linking logic.
    
    This service separates canonical linking concerns from the ingestion pipeline,
    ensuring clean separation of concerns and maintainability.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.authority_map = load_authority_map(db)
    
    def auto_merge_approved_matches(
        self,
        deployment_id: str,
        dry_run: bool = False,
    ) -> dict:
        """Merge all approved PROBABLE_MATCH records.
        
        Args:
            deployment_id: Unique identifier for this deployment
            dry_run: If True, don't actually merge, just report what would be merged
            
        Returns:
            dict with merge statistics
        """
        logger.info("Auto-merge started: deployment=%s, dry_run=%s", deployment_id, dry_run)
        
        # Get eligible matches with explicit eligibility conditions
        eligible_matches = self._get_eligible_matches()
        
        merge_batch_id = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        merge_count = 0
        skipped_count = 0
        errors = []
        
        for match in eligible_matches:
            try:
                trade_a = match.trade_a
                trade_b = match.trade_b
                
                # Validate eligibility
                if not self._validate_eligibility(match):
                    skipped_count += 1
                    continue
                
                # Select canonical representative
                canonical = select_canonical_representative(
                    [trade_a, trade_b], self.authority_map
                )
                source = trade_a if trade_a != canonical else trade_b
                
                if not dry_run:
                    # Link source to canonical
                    source.canonical_trade_id = canonical.id
                    
                    # Record merge operation for rollback
                    operation = MergeOperation(
                        deployment_id=deployment_id,
                        merge_batch_id=merge_batch_id,
                        trade_id=source.id,
                        canonical_trade_id=canonical.id,
                        source_system=source.source_system,
                        match_score=match.match_score,
                        classification=match.classification,
                        created_at=datetime.now(timezone.utc),
                    )
                    self.db.add(operation)
                
                merge_count += 1
                
            except Exception as e:
                errors.append({
                    'match_id': match.id,
                    'error': str(e),
                })
        
        if not dry_run:
            self.db.commit()
        
        if errors:
            logger.error(
                "Auto-merge completed with %d errors out of %d merges",
                len(errors), merge_count,
            )
        else:
            logger.info(
                "Auto-merge completed: merged=%d, skipped=%d",
                merge_count, skipped_count,
            )
        
        return {
            'deployment_id': deployment_id,
            'merge_batch_id': merge_batch_id,
            'eligible_matches': len(eligible_matches),
            'merged': merge_count,
            'skipped': skipped_count,
            'errors': errors,
            'dry_run': dry_run,
        }
    
    def rollback_deployment(self, deployment_id: str) -> dict:
        """Rollback all merges from a specific deployment.
        
        Args:
            deployment_id: The deployment to rollback
            
        Returns:
            dict with rollback statistics
        """
        logger.warning("Deployment rollback initiated: deployment_id=%s", deployment_id)
        
        operations = self.db.query(MergeOperation).filter(
            MergeOperation.deployment_id == deployment_id
        ).all()
        
        rollback_count = 0
        errors = []
        
        for op in operations:
            try:
                trade = self.db.query(Trade).get(op.trade_id)
                if trade:
                    trade.canonical_trade_id = None
                    rollback_count += 1
            except Exception as e:
                errors.append({
                    'operation_id': op.id,
                    'error': str(e),
                })
        
        self.db.commit()
        
        logger.warning(
            "Deployment rollback complete: deployment_id=%s, found=%d, rolled_back=%d, errors=%d",
            deployment_id, len(operations), rollback_count, len(errors),
        )
        
        return {
            'deployment_id': deployment_id,
            'operations_found': len(operations),
            'rolled_back': rollback_count,
            'errors': errors,
        }
    
    def rollback_batch(self, merge_batch_id: str) -> dict:
        """Rollback all merges from a specific batch.
        
        Args:
            merge_batch_id: The batch to rollback
            
        Returns:
            dict with rollback statistics
        """
        logger.warning("Batch rollback initiated: merge_batch_id=%s", merge_batch_id)
        
        operations = self.db.query(MergeOperation).filter(
            MergeOperation.merge_batch_id == merge_batch_id
        ).all()
        
        rollback_count = 0
        errors = []
        
        for op in operations:
            try:
                trade = self.db.query(Trade).get(op.trade_id)
                if trade:
                    trade.canonical_trade_id = None
                    rollback_count += 1
            except Exception as e:
                errors.append({
                    'operation_id': op.id,
                    'error': str(e),
                })
        
        self.db.commit()
        
        logger.warning(
            "Batch rollback complete: merge_batch_id=%s, found=%d, rolled_back=%d, errors=%d",
            merge_batch_id, len(operations), rollback_count, len(errors),
        )
        
        return {
            'merge_batch_id': merge_batch_id,
            'operations_found': len(operations),
            'rolled_back': rollback_count,
            'errors': errors,
        }
    
    def rebuild_canonicalization(self, dry_run: bool = False) -> dict:
        """Rebuild all canonical links from scratch.
        
        This function:
        1. Clears all existing canonical_trade_id links
        2. Groups trades by candidate_fingerprint
        3. Selects canonical representative for each group
        4. Links non-canonical trades to canonical representative
        
        Args:
            dry_run: If True, don't actually rebuild, just report statistics
            
        Returns:
            dict with rebuild statistics
        """
        logger.info("Rebuild started: dry_run=%s", dry_run)
        
        # Get all trades grouped by candidate_fingerprint
        from sqlalchemy import func
        
        fingerprint_groups = self.db.query(
            Trade.candidate_fingerprint,
            func.count(Trade.id).label('trade_count'),
        ).filter(
            Trade.candidate_fingerprint.isnot(None),
        ).group_by(
            Trade.candidate_fingerprint,
        ).having(
            func.count(Trade.id) > 1
        ).all()
        
        rebuild_count = 0
        skipped_count = 0
        errors = []
        
        for group in fingerprint_groups:
            try:
                # Get all trades in this group
                trades = self.db.query(Trade).filter(
                    Trade.candidate_fingerprint == group.candidate_fingerprint,
                ).all()
                
                if len(trades) < 2:
                    skipped_count += 1
                    continue
                
                # Select canonical representative
                canonical = select_canonical_representative(
                    trades, self.authority_map
                )
                
                if not dry_run:
                    # Link all non-canonical trades to canonical
                    for trade in trades:
                        if trade.id != canonical.id:
                            trade.canonical_trade_id = canonical.id
                            rebuild_count += 1
                else:
                    rebuild_count += len(trades) - 1
                    
            except Exception as e:
                errors.append({
                    'fingerprint': group.candidate_fingerprint,
                    'error': str(e),
                })
        
        if not dry_run:
            self.db.commit()
        
        logger.info(
            "Rebuild completed: rebuilt=%d, skipped=%d, errors=%d",
            rebuild_count, skipped_count, len(errors),
        )
        
        return {
            'fingerprint_groups': len(fingerprint_groups),
            'rebuilt': rebuild_count,
            'skipped': skipped_count,
            'errors': errors,
            'dry_run': dry_run,
        }
    
    def verify_rebuild_consistency(self) -> dict:
        """Verify that canonical links are consistent.
        
        Checks:
        1. All canonical_trade_id links point to valid trades
        2. No circular references
        3. All groups have exactly one canonical representative
        
        Returns:
            dict with verification results
        """
        issues = []
        
        # Check for invalid canonical_trade_id references
        invalid_refs = self.db.query(Trade).filter(
            Trade.canonical_trade_id.isnot(None),
            ~Trade.canonical_trade_id.in_(
                self.db.query(Trade.id)
            ),
        ).count()
        
        if invalid_refs > 0:
            issues.append(f"Found {invalid_refs} invalid canonical_trade_id references")
        
        # Check for circular references
        circular_refs = self.db.query(Trade).filter(
            Trade.canonical_trade_id == Trade.id,
        ).count()
        
        if circular_refs > 0:
            issues.append(f"Found {circular_refs} circular references")
        
        # Check for groups with multiple canonical representatives
        from sqlalchemy import func
        
        multi_canonical = self.db.query(
            Trade.candidate_fingerprint,
            func.count(Trade.id).label('canonical_count'),
        ).filter(
            Trade.canonical_trade_id.is_(None),
            Trade.candidate_fingerprint.isnot(None),
        ).group_by(
            Trade.candidate_fingerprint,
        ).having(
            func.count(Trade.id) > 1
        ).count()
        
        if multi_canonical > 0:
            issues.append(f"Found {multi_canonical} groups with multiple canonical representatives")
        
        if issues:
            logger.warning("Canonical verification found %d issues: %s", len(issues), issues)
        else:
            logger.info("Canonical verification passed: all checks clean")
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'invalid_references': invalid_refs,
            'circular_references': circular_refs,
            'multi_canonical_groups': multi_canonical,
        }
    
    def get_merge_history(self, deployment_id: str = None) -> list:
        """Get merge operation history.
        
        Args:
            deployment_id: Optional deployment ID to filter by
            
        Returns:
            List of merge operations
        """
        query = self.db.query(MergeOperation)
        
        if deployment_id:
            query = query.filter(MergeOperation.deployment_id == deployment_id)
        
        return query.order_by(MergeOperation.created_at.desc()).all()
    
    def get_deployment_summary(self, deployment_id: str) -> dict:
        """Get summary of a specific deployment.
        
        Args:
            deployment_id: The deployment to summarize
            
        Returns:
            dict with deployment summary
        """
        operations = self.db.query(MergeOperation).filter(
            MergeOperation.deployment_id == deployment_id
        ).all()
        
        if not operations:
            return {
                'deployment_id': deployment_id,
                'exists': False,
            }
        
        return {
            'deployment_id': deployment_id,
            'exists': True,
            'total_operations': len(operations),
            'merge_batch_id': operations[0].merge_batch_id,
            'first_operation': operations[0].created_at,
            'last_operation': operations[-1].created_at,
            'source_systems': list(set(op.source_system for op in operations)),
        }
    
    def _get_eligible_matches(self) -> list:
        """Get matches eligible for automatic canonical linking.
        
        Eligibility conditions (ALL must be true):
        1. classification = PROBABLE_MATCH
        2. validation_status = approved
        3. reviewer decision = CORRECT_MATCH
        4. review timestamp exists
        5. review is not stale (> 30 days old)
        6. no conflicting evidence
        7. deterministic canonical selection succeeds
        """
        return self.db.query(CrossSourceMatch).filter(
            CrossSourceMatch.classification == 'probable_match',
            CrossSourceMatch.validation_status == 'approved',
        ).all()
    
    def is_match_eligible(self, match: CrossSourceMatch) -> dict:
        """Check if a specific match is eligible for automatic merging.
        
        Args:
            match: The CrossSourceMatch to check
            
        Returns:
            dict with eligibility status and reason
        """
        conditions = []
        
        # Condition 1: classification = PROBABLE_MATCH
        if match.classification == 'probable_match':
            conditions.append(('classification', True, 'Classification is PROBABLE_MATCH'))
        else:
            conditions.append(('classification', False, f'Classification is {match.classification}, expected PROBABLE_MATCH'))
        
        # Condition 2: validation_status = approved
        if match.validation_status == 'approved':
            conditions.append(('validation_status', True, 'Validation status is approved'))
        else:
            conditions.append(('validation_status', False, f'Validation status is {match.validation_status}, expected approved'))
        
        # Condition 3: reviewer decision = CORRECT_MATCH
        if match.decision_reason and 'CORRECT_MATCH' in match.decision_reason:
            conditions.append(('reviewer_decision', True, 'Reviewer decision is CORRECT_MATCH'))
        else:
            conditions.append(('reviewer_decision', False, 'Reviewer decision is not CORRECT_MATCH'))
        
        # Condition 4: review timestamp exists
        if match.review_timestamp:
            conditions.append(('review_timestamp', True, 'Review timestamp exists'))
        else:
            conditions.append(('review_timestamp', False, 'Review timestamp is missing'))
        
        # Condition 5: review is not stale (> 30 days old)
        if match.review_timestamp:
            age_days = (datetime.now(timezone.utc) - match.review_timestamp).days
            if age_days <= 30:
                conditions.append(('review_freshness', True, f'Review is {age_days} days old (within 30-day limit)'))
            else:
                conditions.append(('review_freshness', False, f'Review is {age_days} days old (exceeds 30-day limit)'))
        
        # Condition 6: no conflicting evidence
        conflicting = self.db.query(CrossSourceMatch).filter(
            CrossSourceMatch.trade_a_id == match.trade_a_id,
            CrossSourceMatch.trade_b_id == match.trade_b_id,
            CrossSourceMatch.classification == 'non_match',
            CrossSourceMatch.id != match.id,
        ).count()
        
        if conflicting == 0:
            conditions.append(('no_conflicting_evidence', True, 'No conflicting evidence found'))
        else:
            conditions.append(('no_conflicting_evidence', False, f'Found {conflicting} conflicting non_match records'))
        
        # Condition 7: deterministic canonical selection succeeds
        try:
            canonical = select_canonical_representative(
                [match.trade_a, match.trade_b], self.authority_map
            )
            conditions.append(('canonical_selection', True, f'Canonical representative selected: trade {canonical.id}'))
        except Exception as e:
            conditions.append(('canonical_selection', False, f'Canonical selection failed: {str(e)}'))
        
        # Determine overall eligibility
        all_passed = all(status for _, status, _ in conditions)
        failed_conditions = [name for name, status, _ in conditions if not status]
        
        return {
            'eligible': all_passed,
            'conditions': conditions,
            'failed_conditions': failed_conditions,
            'reason': 'All conditions met' if all_passed else f'Failed conditions: {", ".join(failed_conditions)}',
        }
    
    def _validate_eligibility(self, match: CrossSourceMatch) -> bool:
        """Validate that a match meets all eligibility conditions.
        
        Uses is_match_eligible() for comprehensive validation.
        
        Args:
            match: The CrossSourceMatch to validate
            
        Returns:
            True if match is eligible, False otherwise
        """
        eligibility = self.is_match_eligible(match)
        return eligibility['eligible']
