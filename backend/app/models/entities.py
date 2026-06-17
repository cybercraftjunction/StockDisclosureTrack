import enum
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PersonType(str, enum.Enum):
    politician = "politician"
    insider = "insider"


class TransactionType(str, enum.Enum):
    buy = "buy"
    sell = "sell"
    partial_sale = "partial_sale"
    option = "option"
    exchange = "exchange"


class MarketCapCategory(str, enum.Enum):
    mega = "mega"
    large = "large"
    mid = "mid"
    small = "small"
    micro = "micro"


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    org_type: Mapped[str] = mapped_column(String(64), default="government")
    jurisdiction: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    individuals: Mapped[list["Individual"]] = relationship(back_populates="organization")


class Sector(Base):
    __tablename__ = "sectors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    gics_code: Mapped[str | None] = mapped_column(String(16))

    assets: Mapped[list["Asset"]] = relationship(back_populates="sector")


class SectorMapping(Base):
    """Local ticker-to-sector mapping for enrichment."""
    __tablename__ = "sector_mappings"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str] = mapped_column(String(16), unique=True, index=True, nullable=False)
    sector_name: Mapped[str] = mapped_column(String(128), nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="static")
    # source: "static" (seeded), "api" (fetched from Yahoo Finance), "manual"
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))


class Individual(Base):
    __tablename__ = "individuals"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    person_type: Mapped[PersonType] = mapped_column(Enum(PersonType), nullable=False)
    title: Mapped[str | None] = mapped_column(String(255))
    bio: Mapped[str | None] = mapped_column(Text)
    organization_id: Mapped[int | None] = mapped_column(ForeignKey("organizations.id"))
    party: Mapped[str | None] = mapped_column(String(64))
    state: Mapped[str | None] = mapped_column(String(8))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    transparency_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    avg_disclosure_lag_days: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )

    organization: Mapped[Organization | None] = relationship(back_populates="individuals")
    trades: Mapped[list["Trade"]] = relationship(back_populates="individual")
    inferred_positions: Mapped[list["InferredPosition"]] = relationship(back_populates="politician")


class Asset(Base):
    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str] = mapped_column(String(16), unique=True, index=True, nullable=False)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    sector_id: Mapped[int | None] = mapped_column(ForeignKey("sectors.id"))
    market_cap_category: Mapped[MarketCapCategory | None] = mapped_column(
        Enum(MarketCapCategory)
    )
    exchange: Mapped[str | None] = mapped_column(String(32))

    sector: Mapped[Sector | None] = relationship(back_populates="assets")
    trades: Mapped[list["Trade"]] = relationship(back_populates="asset")
    price_history: Mapped[list["PriceHistory"]] = relationship(back_populates="asset")


class Filing(Base):
    __tablename__ = "filings"

    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[str | None] = mapped_column(String(128), unique=True)
    filing_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text)
    filed_at: Mapped[date | None] = mapped_column(Date)
    raw_payload: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    trades: Mapped[list["Trade"]] = relationship(back_populates="filing")


class Trade(Base):
    __tablename__ = "trades"
    __table_args__ = (
        Index("ix_trades_transaction_date", "transaction_date"),
        Index("ix_trades_disclosure_date", "disclosure_date"),
        Index("ix_trades_individual_asset", "individual_id", "asset_id"),
        UniqueConstraint("source_fingerprint", "individual_id", name="uq_trade_source_fingerprint"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    individual_id: Mapped[int] = mapped_column(ForeignKey("individuals.id"), nullable=False)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), nullable=False)
    filing_id: Mapped[int | None] = mapped_column(ForeignKey("filings.id"))
    transaction_type: Mapped[TransactionType] = mapped_column(Enum(TransactionType))
    amount_min: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    amount_max: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    estimated_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    shares: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False)
    disclosure_date: Mapped[date] = mapped_column(Date, nullable=False)
    disclosure_lag_days: Mapped[int | None] = mapped_column(Integer)
    source_url: Mapped[str | None] = mapped_column(Text)
    source_hash: Mapped[str | None] = mapped_column(String(64))
    source_fingerprint: Mapped[str | None] = mapped_column(String(128), index=True)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text)
    # Denormalized disclosure fields for query convenience
    politician_slug: Mapped[str | None] = mapped_column(String(128), index=True)
    politician_name: Mapped[str | None] = mapped_column(String(255))
    asset_name: Mapped[str | None] = mapped_column(String(255))
    source_system: Mapped[str | None] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Canonicalization fields
    canonical_trade_id: Mapped[int | None] = mapped_column(ForeignKey("trades.id"))
    candidate_fingerprint: Mapped[str | None] = mapped_column(String(128), index=True)

    individual: Mapped[Individual] = relationship(back_populates="trades")
    asset: Mapped[Asset] = relationship(back_populates="trades")
    filing: Mapped[Filing | None] = relationship(back_populates="trades")
    performance: Mapped["TradePerformance | None"] = relationship(
        back_populates="trade", uselist=False
    )
    canonical: Mapped["Trade | None"] = relationship(
        remote_side="Trade.id",
        foreign_keys=[canonical_trade_id],
    )
    source_observations: Mapped[list["Trade"]] = relationship(
        foreign_keys=[canonical_trade_id],
        viewonly=True,
        overlaps="canonical",
    )


class SourceAuthority(Base):
    """Configuration table for source-level authority ranking."""
    __tablename__ = "source_authority"

    source_system: Mapped[str] = mapped_column(String(64), primary_key=True)
    authority_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class PriceHistory(Base):
    __tablename__ = "price_history"
    __table_args__ = (
        UniqueConstraint("asset_id", "price_date", name="uq_price_asset_date"),
        Index("ix_price_history_date", "price_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), nullable=False)
    price_date: Mapped[date] = mapped_column(Date, nullable=False)
    close_price: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    volume: Mapped[int | None] = mapped_column(Integer)

    asset: Mapped[Asset] = relationship(back_populates="price_history")


class TradePerformance(Base):
    __tablename__ = "trade_performance"

    id: Mapped[int] = mapped_column(primary_key=True)
    trade_id: Mapped[int] = mapped_column(ForeignKey("trades.id"), unique=True)
    return_7d: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    return_30d: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    return_90d: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    return_180d: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    return_365d: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    benchmark_return_30d: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    is_winner: Mapped[bool | None] = mapped_column(Boolean)
    calculated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    trade: Mapped[Trade] = relationship(back_populates="performance")


class PositionEvidence(Base):
    """Evidence record linking a position inference to source disclosures."""
    __tablename__ = "position_evidence"
    __table_args__ = (
        Index("idx_evidence_politician_ticker", "politician_id", "ticker"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    politician_id: Mapped[int] = mapped_column(ForeignKey("individuals.id"), nullable=False)
    ticker: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    evidence_type: Mapped[str] = mapped_column(String(32), nullable=False)
    # BUY_DISCLOSURE, SELL_DISCLOSURE, EXCHANGE_DISCLOSURE, RECENT_ACTIVITY, REPEATED_BUYING, LONG_TERM_ACTIVITY
    evidence_weight: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    evidence_date: Mapped[date] = mapped_column(Date, nullable=False)
    disclosure_id: Mapped[int | None] = mapped_column(ForeignKey("trades.id"))
    position_id: Mapped[int | None] = mapped_column(ForeignKey("inferred_positions.id"))
    metadata_json: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    politician: Mapped[Individual] = relationship()
    disclosure: Mapped[Trade | None] = relationship()
    position: Mapped["InferredPosition | None"] = relationship()


class InferredPosition(Base):
    """Disclosure-derived position inference with transparent confidence scoring."""
    __tablename__ = "inferred_positions"
    __table_args__ = (
        UniqueConstraint("politician_id", "ticker", name="uq_inferred_position"),
        Index("idx_inferred_politician", "politician_id"),
        Index("idx_inferred_ticker", "ticker"),
        Index("idx_inferred_status", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    politician_id: Mapped[int] = mapped_column(ForeignKey("individuals.id"), nullable=False)
    ticker: Mapped[str] = mapped_column(String(16), nullable=False)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNCERTAIN")
    # VERY_LIKELY_ACTIVE, LIKELY_ACTIVE, UNCERTAIN, LIKELY_EXITED, PRESUMED_EXITED

    confidence_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # 0-100
    algorithm_version: Mapped[str] = mapped_column(String(16), nullable=False, default="1.0")

    # Component scores for explainability
    recency_score: Mapped[int | None] = mapped_column(Integer)
    buy_frequency_score: Mapped[int | None] = mapped_column(Integer)
    sell_activity_score: Mapped[int | None] = mapped_column(Integer)
    latest_signal_score: Mapped[int | None] = mapped_column(Integer)
    persistence_score: Mapped[int | None] = mapped_column(Integer)

    first_seen: Mapped[date | None] = mapped_column(Date)
    last_seen: Mapped[date | None] = mapped_column(Date)
    buy_count: Mapped[int] = mapped_column(default=0)
    sell_count: Mapped[int] = mapped_column(default=0)
    last_transaction_type: Mapped[str | None] = mapped_column(String(16))

    supporting_disclosures: Mapped[int] = mapped_column(default=0)
    evidence_summary: Mapped[dict | None] = mapped_column(JSON)
    confidence_breakdown: Mapped[dict | None] = mapped_column(JSON)

    recalculated_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )

    politician: Mapped[Individual] = relationship()


class SyncCheckpoint(Base):
    """Tracks sync progress per source for resume-after-interruption."""
    __tablename__ = "sync_checkpoints"

    source: Mapped[str] = mapped_column(String(64), primary_key=True)
    last_page: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    last_transaction_date: Mapped[date | None] = mapped_column(Date)
    last_disclosure_date: Mapped[date | None] = mapped_column(Date)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime)
    total_records_synced: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )


class SyncRun(Base):
    """Audit trail for every sync, backfill, and rebuild operation."""
    __tablename__ = "sync_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_type: Mapped[str] = mapped_column(String(32), nullable=False)
    # 'backfill', 'incremental', 'rebuild', 'coverage_check'
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    records_found: Mapped[int] = mapped_column(Integer, default=0)
    records_inserted: Mapped[int] = mapped_column(Integer, default=0)
    records_updated: Mapped[int] = mapped_column(Integer, default=0)
    records_skipped: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="running")
    # 'running', 'success', 'partial', 'failed'
    error_message: Mapped[str | None] = mapped_column(Text)
    duration_seconds: Mapped[float | None] = mapped_column(Numeric(10, 2))


class SourceCoverage(Base):
    """Tracks coverage and health metrics per data source."""
    __tablename__ = "source_coverage"

    source: Mapped[str] = mapped_column(String(64), primary_key=True)
    earliest_available: Mapped[date | None] = mapped_column(Date)
    latest_available: Mapped[date | None] = mapped_column(Date)
    earliest_stored: Mapped[date | None] = mapped_column(Date)
    latest_stored: Mapped[date | None] = mapped_column(Date)
    total_available: Mapped[int | None] = mapped_column(Integer)
    total_stored: Mapped[int | None] = mapped_column(Integer)
    coverage_pct: Mapped[float | None] = mapped_column(Numeric(5, 2))
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime)
    # Health tracking fields
    last_successful_sync: Mapped[datetime | None] = mapped_column(DateTime)
    last_attempted_sync: Mapped[datetime | None] = mapped_column(DateTime)
    newest_disclosure_date: Mapped[date | None] = mapped_column(Date)
    newest_transaction_date: Mapped[date | None] = mapped_column(Date)
    records_fetched: Mapped[int] = mapped_column(Integer, default=0)
    records_ingested: Mapped[int] = mapped_column(Integer, default=0)
    records_skipped: Mapped[int] = mapped_column(Integer, default=0)
    parser_failure_count: Mapped[int] = mapped_column(Integer, default=0)
    last_parser_error: Mapped[str | None] = mapped_column(Text)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(Text)
    last_sync_duration_seconds: Mapped[float | None] = mapped_column(Numeric(10, 2))
    is_stale: Mapped[bool] = mapped_column(Boolean, default=False)
    stale_threshold_days: Mapped[int] = mapped_column(Integer, default=7)
    warning_threshold_hours: Mapped[int | None] = mapped_column(Integer)
    critical_threshold_hours: Mapped[int | None] = mapped_column(Integer)
    alert_level: Mapped[str | None] = mapped_column(String(32))


class CrossSourceMatch(Base):
    """Stores cross-source matching candidates for validation.

    This table tracks potential matches between trades from different sources
    for validation purposes. NO auto-merge occurs until manual precision is measured.
    """
    __tablename__ = "cross_source_matches"
    __table_args__ = (
        Index("ix_cross_source_matches_relaxed_fp", "relaxed_fingerprint"),
        Index("ix_cross_source_matches_classification", "classification"),
        Index("ix_cross_source_matches_validation_status", "validation_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    trade_a_id: Mapped[int] = mapped_column(ForeignKey("trades.id"), nullable=False)
    trade_b_id: Mapped[int] = mapped_column(ForeignKey("trades.id"), nullable=False)
    source_a: Mapped[str] = mapped_column(String(64), nullable=False)
    source_b: Mapped[str] = mapped_column(String(64), nullable=False)

    # Matching signals
    relaxed_fingerprint: Mapped[str] = mapped_column(String(128), nullable=False)
    match_score: Mapped[float] = mapped_column(nullable=False)
    classification: Mapped[str] = mapped_column(String(32), nullable=False)
    # EXACT_MATCH, PROBABLE_MATCH, AMBIGUOUS_MATCH, NON_MATCH

    # Signal breakdown (JSON)
    signal_breakdown: Mapped[str | None] = mapped_column(Text)

    # Validation status
    validation_status: Mapped[str] = mapped_column(String(32), default="pending_validation")
    # Options: pending_validation, approved, rejected, manual_review

    # Audit trail (CORRECTION 6)
    decision_reason: Mapped[str | None] = mapped_column(Text)  # JSON: reason for decision
    reviewed_by: Mapped[str | None] = mapped_column(String(128))  # Who/what made the decision
    review_timestamp: Mapped[datetime | None] = mapped_column(DateTime)  # When decision was made

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    validated_at: Mapped[datetime | None] = mapped_column(DateTime)

    # Relationships
    trade_a: Mapped[Trade] = relationship(foreign_keys=[trade_a_id])
    trade_b: Mapped[Trade] = relationship(foreign_keys=[trade_b_id])


class MergeOperation(Base):
    """Tracks merge operations for deployment-scoped rollback.
    
    This model records every canonical linking operation, enabling:
    - Deployment-scoped rollback (rollback all merges from a specific deployment)
    - Batch rollback (rollback all merges from a specific batch)
    - Audit trail for compliance and debugging
    """
    __tablename__ = "merge_operations"
    __table_args__ = (
        Index("ix_merge_operations_deployment_id", "deployment_id"),
        Index("ix_merge_operations_merge_batch_id", "merge_batch_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    
    # Deployment metadata
    deployment_id: Mapped[str] = mapped_column(String(128), nullable=False)
    merge_batch_id: Mapped[str] = mapped_column(String(128), nullable=False)
    
    # Merge details
    trade_id: Mapped[int] = mapped_column(ForeignKey("trades.id"), nullable=False)
    canonical_trade_id: Mapped[int] = mapped_column(ForeignKey("trades.id"), nullable=False)
    source_system: Mapped[str] = mapped_column(String(64), nullable=False)
    match_score: Mapped[float] = mapped_column(nullable=False)
    classification: Mapped[str] = mapped_column(String(32), nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    trade: Mapped[Trade] = relationship(foreign_keys=[trade_id])
    canonical_trade: Mapped[Trade] = relationship(foreign_keys=[canonical_trade_id])
