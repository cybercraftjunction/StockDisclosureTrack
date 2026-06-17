import json
import logging

from sqlalchemy.orm import Session

from app.analytics.lag import compute_disclosure_lag
from app.analytics.performance import compute_trade_returns, is_winning_trade
from app.models.entities import (
    Asset,
    Filing,
    Individual,
    MarketCapCategory,
    PriceHistory,
    Sector,
    Trade,
    TradePerformance,
    TransactionType,
)
from app.services.analytics_service import refresh_individual_metrics
from app.services.position_inference_engine import PositionInferenceEngine
from app.services.sector_enrichment import lookup_sector_with_fallback
from app.services.trade_service import make_source_hash, make_source_fingerprint
from app.services.matching_engine import make_candidate_fingerprint

logger = logging.getLogger(__name__)


class IngestionPipeline:
    """ETL pipeline: normalize, validate, deduplicate, persist."""

    def __init__(self, db: Session):
        self.db = db

    def upsert_sector(self, name: str) -> Sector:
        sector = self.db.query(Sector).filter(Sector.name == name).first()
        if not sector:
            sector = Sector(name=name)
            self.db.add(sector)
            self.db.flush()
        return sector

    def upsert_asset(
        self,
        ticker: str,
        company_name: str,
        sector_name: str | None = None,
        market_cap: str | None = None,
    ) -> Asset:
        ticker = ticker.upper().strip()
        asset = self.db.query(Asset).filter(Asset.ticker == ticker).first()

        # Enrich sector from local mapping or Yahoo Finance if not provided
        if not sector_name and (asset is None or not asset.sector_id):
            sector_name = lookup_sector_with_fallback(self.db, ticker)

        sector_id = None
        if sector_name:
            sector_id = self.upsert_sector(sector_name).id
        cap = MarketCapCategory(market_cap) if market_cap else None
        if not asset:
            asset = Asset(
                ticker=ticker,
                company_name=company_name,
                sector_id=sector_id,
                market_cap_category=cap,
            )
            self.db.add(asset)
            self.db.flush()
        elif sector_id and not asset.sector_id:
            # Backfill sector for existing assets that lack it
            asset.sector_id = sector_id
        return asset

    def ingest_trade_record(self, record: dict) -> Trade | None:
        """Record from disclosure source after normalization."""
        individual = (
            self.db.query(Individual).filter(Individual.slug == record["individual_slug"]).first()
        )
        if not individual:
            logger.warning("Unknown individual: %s", record.get("individual_slug"))
            return None

        asset = self.upsert_asset(
            record["ticker"],
            record["company_name"],
            record.get("sector_name"),
            record.get("market_cap"),
        )

        tx_type = TransactionType(record["transaction_type"])
        tx_date = record["transaction_date"]
        disc_date = record["disclosure_date"]
        lag = compute_disclosure_lag(tx_date, disc_date)
        amount_min = record.get("amount_min")
        source_hash = make_source_hash(
            individual.id, asset.ticker, tx_date, tx_type.value, amount_min
        )
        source_fingerprint = make_source_fingerprint(
            source_system=record.get("source", ""),
            individual_slug=record["individual_slug"],
            ticker=asset.ticker,
            tx_date=tx_date,
            tx_type=tx_type.value,
            amount_min=amount_min,
            filing_external_id=record.get("filing_external_id"),
        )

        existing = (
            self.db.query(Trade)
            .filter(
                Trade.individual_id == individual.id,
                Trade.source_fingerprint == source_fingerprint,
            )
            .first()
        )
        if existing:
            logger.debug("Duplicate trade skipped: %s", source_hash)
            return None

        filing = None
        if record.get("filing_external_id"):
            filing = self.db.query(Filing).filter(
                Filing.external_id == record["filing_external_id"]
            ).first()
            if not filing:
                raw = record.get("raw_payload")
                if isinstance(raw, dict):
                    raw = json.dumps(raw)
                filing = Filing(
                    external_id=record["filing_external_id"],
                    filing_type=record.get("filing_type", "PTR"),
                    source=record.get("source", "congress"),
                    source_url=record.get("source_url"),
                    filed_at=disc_date,
                    raw_payload=raw,
                )
                self.db.add(filing)
                self.db.flush()

        trade = Trade(
            individual_id=individual.id,
            asset_id=asset.id,
            filing_id=filing.id if filing else None,
            transaction_type=tx_type,
            amount_min=amount_min,
            amount_max=record.get("amount_max"),
            estimated_value=record.get("estimated_value"),
            shares=record.get("shares"),
            transaction_date=tx_date,
            disclosure_date=disc_date,
            disclosure_lag_days=lag,
            source_url=record.get("source_url"),
            source_hash=source_hash,
            source_fingerprint=source_fingerprint,
            is_anomaly=record.get("is_anomaly", False),
            # Denormalized disclosure fields
            politician_slug=record.get("individual_slug"),
            politician_name=record.get("full_name"),
            asset_name=record.get("company_name"),
            source_system=record.get("source"),
        )

        # Canonicalization: compute candidate fingerprint and link to canonical group
        candidate_fp = make_candidate_fingerprint(
            individual_slug=record["individual_slug"],
            ticker=asset.ticker,
            tx_date=tx_date,
            tx_type=tx_type.value,
            amount_min=amount_min,
        )
        trade.candidate_fingerprint = candidate_fp

        existing_canonical = (
            self.db.query(Trade)
            .filter(
                Trade.candidate_fingerprint == candidate_fp,
                Trade.canonical_trade_id.is_(None),
            )
            .first()
        )
        if existing_canonical:
            trade.canonical_trade_id = existing_canonical.id
        else:
            trade.canonical_trade_id = None

        self.db.add(trade)
        self.db.flush()
        self._compute_performance(trade)
        refresh_individual_metrics(self.db, individual.id)
        # Trigger position inference for this politician
        try:
            engine = PositionInferenceEngine(self.db)
            engine.infer_positions_for_ticker(
                politician_id=individual.id,
                ticker=asset.ticker,
                company_name=asset.company_name,
            )
        except Exception:
            logger.warning(
                "Position inference failed for %s/%s",
                individual.slug,
                asset.ticker,
                exc_info=True,
            )
        return trade

    def _compute_performance(self, trade: Trade) -> None:
        prices = {
            p.price_date: p.close_price
            for p in self.db.query(PriceHistory)
            .filter(PriceHistory.asset_id == trade.asset_id)
            .all()
        }
        if not prices:
            return
        returns = compute_trade_returns(
            trade.transaction_type.value, trade.transaction_date, prices
        )
        perf = TradePerformance(
            trade_id=trade.id,
            return_7d=returns.get("return_7d"),
            return_30d=returns.get("return_30d"),
            return_90d=returns.get("return_90d"),
            return_180d=returns.get("return_180d"),
            return_365d=returns.get("return_365d"),
            is_winner=is_winning_trade(returns.get("return_30d")),
        )
        self.db.add(perf)

    def commit(self) -> None:
        self.db.commit()
