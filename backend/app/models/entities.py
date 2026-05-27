import enum
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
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
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    individuals: Mapped[list["Individual"]] = relationship(back_populates="organization")


class Sector(Base):
    __tablename__ = "sectors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    gics_code: Mapped[str | None] = mapped_column(String(16))

    assets: Mapped[list["Asset"]] = relationship(back_populates="sector")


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
    win_rate: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    organization: Mapped[Organization | None] = relationship(back_populates="individuals")
    trades: Mapped[list["Trade"]] = relationship(back_populates="individual")
    portfolio_snapshots: Mapped[list["PortfolioSnapshot"]] = relationship(
        back_populates="individual"
    )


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
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    trades: Mapped[list["Trade"]] = relationship(back_populates="filing")


class Trade(Base):
    __tablename__ = "trades"
    __table_args__ = (
        Index("ix_trades_transaction_date", "transaction_date"),
        Index("ix_trades_disclosure_date", "disclosure_date"),
        Index("ix_trades_individual_asset", "individual_id", "asset_id"),
        UniqueConstraint(
            "individual_id",
            "asset_id",
            "transaction_date",
            "transaction_type",
            "amount_min",
            "source_hash",
            name="uq_trade_dedup",
        ),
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
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    individual: Mapped[Individual] = relationship(back_populates="trades")
    asset: Mapped[Asset] = relationship(back_populates="trades")
    filing: Mapped[Filing | None] = relationship(back_populates="trades")
    performance: Mapped["TradePerformance | None"] = relationship(
        back_populates="trade", uselist=False
    )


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


class PortfolioSnapshot(Base):
    __tablename__ = "portfolio_snapshots"
    __table_args__ = (Index("ix_portfolio_snapshot_date", "snapshot_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    individual_id: Mapped[int] = mapped_column(ForeignKey("individuals.id"), nullable=False)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), nullable=False)
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    weight_pct: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    estimated_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    concentration_score: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))

    individual: Mapped[Individual] = relationship(back_populates="portfolio_snapshots")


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
    calculated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    trade: Mapped[Trade] = relationship(back_populates="performance")
