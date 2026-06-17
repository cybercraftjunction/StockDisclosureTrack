"""
Data integrity tests for the Position Inference Engine.

Verifies that:
1. No inferred position originates from seed data
2. Every inferred position traces back to at least one disclosure
3. No market value is generated without explicit source data
4. No share count is generated without explicit source data
5. Confidence scores are reproducible
6. Status derivation follows the 5-level model
7. Evidence records link to valid disclosure records
8. Evidence weights sum correctly to confidence score components
"""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base
from app.models.entities import (
    Asset,
    InferredPosition,
    Individual,
    Organization,
    PersonType,
    PositionEvidence,
    Sector,
    Trade,
    TransactionType,
)
from app.services.position_inference_engine import (
    PositionInferenceEngine,
    _compute_buy_frequency_score,
    _compute_persistence_score,
    _compute_recency_score,
    _compute_sell_activity_score,
    _derive_status,
)


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture
def sector(db_session: Session) -> Sector:
    s = Sector(name="Technology")
    db_session.add(s)
    db_session.flush()
    return s


@pytest.fixture
def org(db_session: Session) -> Organization:
    o = Organization(name="Test Corp", org_type="corporate")
    db_session.add(o)
    db_session.flush()
    return o


@pytest.fixture
def individual(db_session: Session, org: Organization) -> Individual:
    ind = Individual(
        slug="test-person",
        full_name="Test Person",
        person_type=PersonType.politician,
        organization_id=org.id,
    )
    db_session.add(ind)
    db_session.flush()
    return ind


@pytest.fixture
def asset(db_session: Session, sector: Sector) -> Asset:
    a = Asset(
        ticker="TEST",
        company_name="Test Corp",
        sector_id=sector.id,
        market_cap_category="large",
    )
    db_session.add(a)
    db_session.flush()
    return a


# ── Confidence Scoring Tests ──────────────────────────────────────


def test_recency_score_boundaries():
    assert _compute_recency_score(15) == 40  # < 30 days
    assert _compute_recency_score(29) == 40
    assert _compute_recency_score(60) == 30  # < 90 days
    assert _compute_recency_score(89) == 30
    assert _compute_recency_score(150) == 20  # < 180 days
    assert _compute_recency_score(179) == 20
    assert _compute_recency_score(300) == 10  # < 365 days
    assert _compute_recency_score(364) == 10
    assert _compute_recency_score(400) == 0  # > 365 days


def test_buy_frequency_score():
    assert _compute_buy_frequency_score(0) == 0
    assert _compute_buy_frequency_score(1) == 10
    assert _compute_buy_frequency_score(2) == 15
    assert _compute_buy_frequency_score(3) == 20
    assert _compute_buy_frequency_score(4) == 20
    assert _compute_buy_frequency_score(5) == 30
    assert _compute_buy_frequency_score(10) == 30


def test_sell_activity_score():
    assert _compute_sell_activity_score(0) == 0
    assert _compute_sell_activity_score(1) == -10
    assert _compute_sell_activity_score(2) == -20
    assert _compute_sell_activity_score(3) == -30
    assert _compute_sell_activity_score(5) == -30


def test_persistence_score():
    today = date.today()
    assert _compute_persistence_score(today - timedelta(days=365), today) == 0
    assert _compute_persistence_score(today - timedelta(days=731), today) == 15
    assert _compute_persistence_score(today - timedelta(days=1095), today) == 15


def test_derive_status():
    assert _derive_status(85, 0, 30) == "VERY_LIKELY_ACTIVE"
    assert _derive_status(65, 0, 60) == "LIKELY_ACTIVE"
    assert _derive_status(45, 0, 100) == "UNCERTAIN"
    assert _derive_status(30, 2, 200) == "LIKELY_EXITED"
    assert _derive_status(20, 0, 400) == "PRESUMED_EXITED"


# ── Integrity Tests ───────────────────────────────────────────────


def test_inferred_position_traces_to_disclosure(
    db_session: Session, individual: Individual, asset: Asset
):
    """Every inferred position must trace back to at least one disclosure."""
    db_session.add(
        Trade(
            individual_id=individual.id,
            asset_id=asset.id,
            transaction_type=TransactionType.buy,
            amount_min=Decimal("50000"),
            amount_max=Decimal("100000"),
            transaction_date=date.today() - timedelta(days=10),
            disclosure_date=date.today() - timedelta(days=5),
            source_hash="test1",
        )
    )
    db_session.flush()

    engine = PositionInferenceEngine(db_session)
    positions = engine.infer_all_positions(individual.id)

    assert len(positions) == 1
    pos = positions[0]
    assert pos.supporting_disclosures >= 1
    assert pos.ticker == "TEST"


def test_no_market_value_generated(
    db_session: Session, individual: Individual, asset: Asset
):
    """InferredPosition must not contain market_value or shares fields."""
    db_session.add(
        Trade(
            individual_id=individual.id,
            asset_id=asset.id,
            transaction_type=TransactionType.buy,
            transaction_date=date.today() - timedelta(days=10),
            disclosure_date=date.today() - timedelta(days=5),
            source_hash="test1",
        )
    )
    db_session.flush()

    engine = PositionInferenceEngine(db_session)
    positions = engine.infer_all_positions(individual.id)

    pos = positions[0]
    assert not hasattr(pos, "market_value") or pos.__table__.columns.get("market_value") is None
    assert not hasattr(pos, "shares") or pos.__table__.columns.get("shares") is None


def test_confidence_scores_reproducible(
    db_session: Session, individual: Individual, asset: Asset
):
    """Running inference twice with same data should produce same confidence."""
    for i in range(3):
        db_session.add(
            Trade(
                individual_id=individual.id,
                asset_id=asset.id,
                transaction_type=TransactionType.buy,
                transaction_date=date.today() - timedelta(days=30 + i * 30),
                disclosure_date=date.today() - timedelta(days=25 + i * 30),
                source_hash=f"b{i}",
            )
        )
    db_session.flush()

    engine = PositionInferenceEngine(db_session)
    pos1 = engine.infer_positions_for_ticker(
        individual.id, "TEST", "Test Corp"
    )
    confidence1 = pos1.confidence_score

    # Re-run
    pos2 = engine.infer_positions_for_ticker(
        individual.id, "TEST", "Test Corp"
    )
    confidence2 = pos2.confidence_score

    assert confidence1 == confidence2


def test_five_level_status_model(
    db_session: Session, individual: Individual, asset: Asset
):
    """Status must be one of the 5 defined levels."""
    # Create trades that should yield VERY_LIKELY_ACTIVE
    for i in range(5):
        db_session.add(
            Trade(
                individual_id=individual.id,
                asset_id=asset.id,
                transaction_type=TransactionType.buy,
                transaction_date=date.today() - timedelta(days=i * 10),
                disclosure_date=date.today() - timedelta(days=i * 10 - 5),
                source_hash=f"b{i}",
            )
        )
    db_session.flush()

    engine = PositionInferenceEngine(db_session)
    pos = engine.infer_positions_for_ticker(individual.id, "TEST", "Test Corp")

    valid_statuses = {
        "VERY_LIKELY_ACTIVE",
        "LIKELY_ACTIVE",
        "UNCERTAIN",
        "LIKELY_EXITED",
        "PRESUMED_EXITED",
    }
    assert pos.status in valid_statuses


def test_evidence_records_link_to_disclosures(
    db_session: Session, individual: Individual, asset: Asset
):
    """Evidence records for BUY/SELL should link back to trade IDs."""
    trade = Trade(
        individual_id=individual.id,
        asset_id=asset.id,
        transaction_type=TransactionType.buy,
        transaction_date=date.today() - timedelta(days=10),
        disclosure_date=date.today() - timedelta(days=5),
        source_hash="test1",
    )
    db_session.add(trade)
    db_session.flush()

    engine = PositionInferenceEngine(db_session)
    engine.infer_positions_for_ticker(individual.id, "TEST", "Test Corp")

    evidence = (
        db_session.query(PositionEvidence)
        .filter(PositionEvidence.politician_id == individual.id)
        .all()
    )
    buy_evidence = [e for e in evidence if e.evidence_type == "BUY_DISCLOSURE"]
    assert len(buy_evidence) == 1
    assert buy_evidence[0].disclosure_id == trade.id


def test_component_scores_sum_to_total(
    db_session: Session, individual: Individual, asset: Asset
):
    """Component scores should be stored and relate to the total confidence."""
    for i in range(3):
        db_session.add(
            Trade(
                individual_id=individual.id,
                asset_id=asset.id,
                transaction_type=TransactionType.buy,
                transaction_date=date.today() - timedelta(days=i * 20),
                disclosure_date=date.today() - timedelta(days=i * 20 - 5),
                source_hash=f"b{i}",
            )
        )
    db_session.flush()

    engine = PositionInferenceEngine(db_session)
    pos = engine.infer_positions_for_ticker(individual.id, "TEST", "Test Corp")

    # All component scores should be stored
    assert pos.recency_score is not None
    assert pos.buy_frequency_score is not None
    assert pos.sell_activity_score is not None
    assert pos.latest_signal_score is not None
    assert pos.persistence_score is not None

    # Sum of components should equal total (clamped to 0-100)
    raw_sum = (
        pos.recency_score
        + pos.buy_frequency_score
        + pos.sell_activity_score
        + pos.latest_signal_score
        + pos.persistence_score
    )
    assert pos.confidence_score == max(0, min(100, raw_sum))


def test_no_seed_data_positions():
    """Inferred positions should never be created from seed data directly.
    This is a structural test — the engine requires actual Trade records."""
    engine = PositionInferenceEngine.__new__(PositionInferenceEngine)
    # The engine should not have any method that generates synthetic positions
    assert not hasattr(engine, "generate_synthetic_positions")
    assert not hasattr(engine, "seed_positions")


def test_evidence_summary_stored(
    db_session: Session, individual: Individual, asset: Asset
):
    """Evidence summary JSON should be stored on inferred positions."""
    for i in range(3):
        db_session.add(
            Trade(
                individual_id=individual.id,
                asset_id=asset.id,
                transaction_type=TransactionType.buy,
                transaction_date=date.today() - timedelta(days=i * 20),
                disclosure_date=date.today() - timedelta(days=i * 20 - 5),
                source_hash=f"b{i}",
            )
        )
    db_session.flush()

    engine = PositionInferenceEngine(db_session)
    pos = engine.infer_positions_for_ticker(individual.id, "TEST", "Test Corp")

    assert pos.evidence_summary is not None
    assert "evidence_types" in pos.evidence_summary
    assert "component_scores" in pos.evidence_summary
    assert "BUY_DISCLOSURE" in pos.evidence_summary["evidence_types"]


def test_algorithm_version_stored(
    db_session: Session, individual: Individual, asset: Asset
):
    """Algorithm version should be recorded for reproducibility."""
    db_session.add(
        Trade(
            individual_id=individual.id,
            asset_id=asset.id,
            transaction_type=TransactionType.buy,
            transaction_date=date.today() - timedelta(days=10),
            disclosure_date=date.today() - timedelta(days=5),
            source_hash="test1",
        )
    )
    db_session.flush()

    engine = PositionInferenceEngine(db_session)
    pos = engine.infer_positions_for_ticker(individual.id, "TEST", "Test Corp")

    assert pos.algorithm_version == "v1.0"


def test_exchange_disclosure_evidence_generated(
    db_session: Session, individual: Individual, asset: Asset
):
    """Exchange transactions must generate EXCHANGE_DISCLOSURE evidence."""
    db_session.add(
        Trade(
            individual_id=individual.id,
            asset_id=asset.id,
            transaction_type=TransactionType.exchange,
            transaction_date=date.today() - timedelta(days=30),
            disclosure_date=date.today() - timedelta(days=25),
            source_hash="exchange1",
        )
    )
    db_session.flush()

    engine = PositionInferenceEngine(db_session)
    pos = engine.infer_positions_for_ticker(individual.id, "TEST", "Test Corp")

    evidence = db_session.query(PositionEvidence).filter(
        PositionEvidence.position_id == pos.id,
        PositionEvidence.evidence_type == "EXCHANGE_DISCLOSURE",
    ).all()

    assert len(evidence) == 1
    assert evidence[0].evidence_weight == Decimal("0")
    assert evidence[0].disclosure_id is not None


def test_exchange_only_position_has_evidence(
    db_session: Session, individual: Individual, asset: Asset
):
    """A position with only exchange trades must still have evidence records."""
    db_session.add(
        Trade(
            individual_id=individual.id,
            asset_id=asset.id,
            transaction_type=TransactionType.exchange,
            transaction_date=date.today() - timedelta(days=60),
            disclosure_date=date.today() - timedelta(days=55),
            source_hash="exchange_only",
        )
    )
    db_session.flush()

    engine = PositionInferenceEngine(db_session)
    pos = engine.infer_positions_for_ticker(individual.id, "TEST", "Test Corp")

    evidence_count = db_session.query(PositionEvidence).filter(
        PositionEvidence.position_id == pos.id,
    ).count()
    assert evidence_count >= 1

    has_exchange = db_session.query(PositionEvidence).filter(
        PositionEvidence.position_id == pos.id,
        PositionEvidence.evidence_type == "EXCHANGE_DISCLOSURE",
    ).first()
    assert has_exchange is not None
