"""Unit tests for CanonicalizationService."""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import Mock, patch, MagicMock

from app.services.canonicalization_service import CanonicalizationService
from app.models.entities import (
    CrossSourceMatch,
    MergeOperation,
    Trade,
    SourceAuthority,
)


class TestCanonicalizationService:
    """Test cases for CanonicalizationService."""

    @pytest.fixture
    def mock_db(self):
        """Create a mock database session."""
        return Mock(spec=['query', 'add', 'commit', 'rollback'])

    @pytest.fixture
    def mock_authority_map(self):
        """Create a mock authority map."""
        return {
            'house_disclosure': 100,
            'capitol_exposed': 100,
            'capitol_trades': 50,
            'sec_edgar': 25,
        }

    @pytest.fixture
    def service(self, mock_db, mock_authority_map):
        """Create a CanonicalizationService instance."""
        with patch('app.services.canonicalization_service.load_authority_map', return_value=mock_authority_map):
            return CanonicalizationService(mock_db)

    @pytest.fixture
    def mock_trade_a(self):
        """Create a mock trade A."""
        trade = Mock(spec=Trade)
        trade.id = 1
        trade.source_system = 'capitol_trades'
        trade.ticker = 'AAPL'
        trade.transaction_date = datetime.now(timezone.utc)
        trade.candidate_fingerprint = 'test_fingerprint_1'
        trade.canonical_trade_id = None
        return trade

    @pytest.fixture
    def mock_trade_b(self):
        """Create a mock trade B."""
        trade = Mock(spec=Trade)
        trade.id = 2
        trade.source_system = 'capitol_exposed'
        trade.ticker = 'AAPL'
        trade.transaction_date = datetime.now(timezone.utc)
        trade.candidate_fingerprint = 'test_fingerprint_2'
        trade.canonical_trade_id = None
        return trade

    @pytest.fixture
    def mock_match(self, mock_trade_a, mock_trade_b):
        """Create a mock cross-source match."""
        match = Mock(spec=CrossSourceMatch)
        match.id = 1
        match.trade_a_id = 1
        match.trade_b_id = 2
        match.trade_a = mock_trade_a
        match.trade_b = mock_trade_b
        match.classification = 'probable_match'
        match.validation_status = 'approved'
        match.decision_reason = '{"decision": "CORRECT_MATCH"}'
        match.review_timestamp = datetime.now(timezone.utc)
        match.match_score = 4.5
        return match

    def test_is_match_eligible_all_conditions_met(self, service, mock_match):
        """Test that a match with all conditions met is eligible."""
        # Mock the conflicting evidence query
        service.db.query.return_value.filter.return_value.count.return_value = 0
        
        result = service.is_match_eligible(mock_match)
        
        assert result['eligible'] is True
        assert len(result['conditions']) == 7
        assert result['failed_conditions'] == []

    def test_is_match_eligible_wrong_classification(self, service, mock_match):
        """Test that a match with wrong classification is not eligible."""
        mock_match.classification = 'ambiguous_match'
        
        result = service.is_match_eligible(mock_match)
        
        assert result['eligible'] is False
        assert 'classification' in result['failed_conditions']

    def test_is_match_eligible_wrong_validation_status(self, service, mock_match):
        """Test that a match with wrong validation status is not eligible."""
        mock_match.validation_status = 'pending_validation'
        
        result = service.is_match_eligible(mock_match)
        
        assert result['eligible'] is False
        assert 'validation_status' in result['failed_conditions']

    def test_is_match_eligible_wrong_reviewer_decision(self, service, mock_match):
        """Test that a match with wrong reviewer decision is not eligible."""
        mock_match.decision_reason = '{"decision": "WRONG"}'

        result = service.is_match_eligible(mock_match)

        assert result['eligible'] is False
        assert 'reviewer_decision' in result['failed_conditions']

    def test_is_match_eligible_missing_review_timestamp(self, service, mock_match):
        """Test that a match with missing review timestamp is not eligible."""
        mock_match.review_timestamp = None
        
        result = service.is_match_eligible(mock_match)
        
        assert result['eligible'] is False
        assert 'review_timestamp' in result['failed_conditions']

    def test_is_match_eligible_stale_review(self, service, mock_match):
        """Test that a match with stale review is not eligible."""
        mock_match.review_timestamp = datetime.now(timezone.utc) - timedelta(days=31)
        
        result = service.is_match_eligible(mock_match)
        
        assert result['eligible'] is False
        assert 'review_freshness' in result['failed_conditions']

    def test_is_match_eligible_conflicting_evidence(self, service, mock_match):
        """Test that a match with conflicting evidence is not eligible."""
        # Mock conflicting evidence query to return 1
        service.db.query.return_value.filter.return_value.count.return_value = 1
        
        result = service.is_match_eligible(mock_match)
        
        assert result['eligible'] is False
        assert 'no_conflicting_evidence' in result['failed_conditions']

    def test_rollback_deployment(self, service, mock_db):
        """Test that rollback_deployment resets canonical_trade_id."""
        # Mock operations
        mock_op = Mock(spec=MergeOperation)
        mock_op.id = 1
        mock_op.trade_id = 1
        
        mock_trade = Mock(spec=Trade)
        mock_trade.id = 1
        
        mock_db.query.return_value.filter.return_value.all.return_value = [mock_op]
        mock_db.query.return_value.get.return_value = mock_trade
        
        result = service.rollback_deployment('deployment_123')
        
        assert result['rolled_back'] == 1
        assert mock_trade.canonical_trade_id is None
        mock_db.commit.assert_called_once()

    def test_rollback_batch(self, service, mock_db):
        """Test that rollback_batch resets canonical_trade_id."""
        # Mock operations
        mock_op = Mock(spec=MergeOperation)
        mock_op.id = 1
        mock_op.trade_id = 1
        
        mock_trade = Mock(spec=Trade)
        mock_trade.id = 1
        
        mock_db.query.return_value.filter.return_value.all.return_value = [mock_op]
        mock_db.query.return_value.get.return_value = mock_trade
        
        result = service.rollback_batch('batch_123')
        
        assert result['rolled_back'] == 1
        assert mock_trade.canonical_trade_id is None
        mock_db.commit.assert_called_once()

    def test_verify_rebuild_consistency_valid(self, service, mock_db):
        """Test that verify_rebuild_consistency returns valid for clean data."""
        with patch.object(mock_db, 'query') as mock_query:
            mock_count_zero = Mock()
            mock_count_zero.filter.return_value.count.return_value = 0
            mock_count_zero.filter.return_value.group_by.return_value.having.return_value.count.return_value = 0

            def side_effect(*args, **kwargs):
                if args and args[0] is Trade.id:
                    return []
                return mock_count_zero

            mock_query.side_effect = side_effect

            result = service.verify_rebuild_consistency()

            assert result['valid'] is True
            assert len(result['issues']) == 0

    def test_verify_rebuild_consistency_invalid_refs(self, service, mock_db):
        """Test that verify_rebuild_consistency detects invalid references."""
        with patch.object(mock_db, 'query') as mock_query:
            mock_invalid = Mock()
            mock_invalid.filter.return_value.count.return_value = 1

            mock_normal = Mock()
            mock_normal.filter.return_value.count.return_value = 0
            mock_normal.filter.return_value.group_by.return_value.having.return_value.count.return_value = 0

            call_count = [0]

            def side_effect(*args, **kwargs):
                if args and args[0] is Trade.id:
                    return []
                call_count[0] += 1
                if call_count[0] == 1:
                    return mock_invalid
                return mock_normal

            mock_query.side_effect = side_effect

            result = service.verify_rebuild_consistency()

            assert result['valid'] is False
            assert any('invalid canonical_trade_id references' in issue for issue in result['issues'])

    def test_get_merge_history(self, service, mock_db):
        """Test that get_merge_history returns operations."""
        mock_op = Mock(spec=MergeOperation)
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [mock_op]
        
        result = service.get_merge_history('deployment_123')
        
        assert len(result) == 1
        assert result[0] == mock_op

    def test_get_deployment_summary_exists(self, service, mock_db):
        """Test that get_deployment_summary returns summary for existing deployment."""
        mock_op = Mock(spec=MergeOperation)
        mock_op.merge_batch_id = 'batch_123'
        mock_op.created_at = datetime.now(timezone.utc)
        mock_op.source_system = 'capitol_trades'
        
        mock_db.query.return_value.filter.return_value.all.return_value = [mock_op]
        
        result = service.get_deployment_summary('deployment_123')
        
        assert result['exists'] is True
        assert result['total_operations'] == 1

    def test_get_deployment_summary_not_exists(self, service, mock_db):
        """Test that get_deployment_summary returns not exists for missing deployment."""
        mock_db.query.return_value.filter.return_value.all.return_value = []
        
        result = service.get_deployment_summary('nonexistent')
        
        assert result['exists'] is False
