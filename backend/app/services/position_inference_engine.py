"""
Position Inference Engine.

Converts disclosure history into inferred exposure with transparent confidence
scoring. Implements the exact scoring formula from the DisclosureTrack refactor spec.

Every confidence score is explainable through evidence records.
"""

import logging
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.entities import (
    Asset,
    InferredPosition,
    PositionEvidence,
    Trade,
    TransactionType,
)

logger = logging.getLogger(__name__)

ALGORITHM_VERSION = "v1.0"


def _days_between(a: date, b: date) -> int:
    return abs((b - a).days)


def _compute_recency_score(days_since_last: int) -> int:
    if days_since_last < 30:
        return 40
    elif days_since_last < 90:
        return 30
    elif days_since_last < 180:
        return 20
    elif days_since_last < 365:
        return 10
    return 0


def _compute_buy_frequency_score(buy_count: int) -> int:
    if buy_count >= 5:
        return 30
    elif buy_count >= 3:
        return 20
    elif buy_count >= 2:
        return 15
    elif buy_count >= 1:
        return 10
    return 0


def _compute_sell_activity_score(sell_count: int) -> int:
    if sell_count >= 3:
        return -30
    elif sell_count >= 2:
        return -20
    elif sell_count >= 1:
        return -10
    return 0


def _compute_latest_signal_score(last_transaction_type: str | None) -> int:
    if last_transaction_type == "buy":
        return 20
    elif last_transaction_type in ("sell", "partial_sale"):
        return -20
    return 0


def _compute_persistence_score(first_date: date, last_date: date) -> int:
    span_years = (last_date - first_date).days / 365.25
    if span_years >= 2:
        return 15
    return 0


def _derive_status(
    confidence_score: int,
    sell_count: int,
    days_since_last: int,
) -> str:
    if confidence_score >= 80:
        return "VERY_LIKELY_ACTIVE"
    elif confidence_score >= 60:
        return "LIKELY_ACTIVE"
    elif confidence_score >= 40:
        return "UNCERTAIN"
    elif sell_count >= 2 and days_since_last > 180:
        return "LIKELY_EXITED"
    else:
        return "PRESUMED_EXITED"


class PositionInferenceEngine:
    """Disclosures → Evidence → Scoring → Inferred Positions."""

    def __init__(self, db: Session):
        self.db = db

    def infer_positions_for_ticker(
        self,
        politician_id: int,
        ticker: str,
        company_name: str,
    ) -> InferredPosition | None:
        """Run inference for a single politician × ticker pair."""
        trades = (
            self.db.query(Trade)
            .filter(
                Trade.individual_id == politician_id,
                Trade.asset_id == self._get_asset_id(ticker),
                Trade.canonical_trade_id.is_(None),  # Only canonical rows
            )
            .order_by(Trade.transaction_date.asc())
            .all()
        )
        if not trades:
            return None

        evidence = self._generate_evidence(politician_id, ticker, trades)
        scoring = self._compute_confidence(trades, evidence)
        position = self._save_inferred_position(
            politician_id=politician_id,
            ticker=ticker,
            company_name=company_name,
            scoring=scoring,
            trades=trades,
            evidence=evidence,
        )
        return position

    def infer_all_positions(self, politician_id: int) -> list[InferredPosition]:
        """Run full inference for all tickers traded by a politician."""
        asset_rows = (
            self.db.query(Trade.asset_id)
            .filter(
                Trade.individual_id == politician_id,
                Trade.canonical_trade_id.is_(None),  # Only canonical rows
            )
            .distinct()
            .all()
        )
        if not asset_rows:
            return []

        asset_ids = [r[0] for r in asset_rows]
        assets = self.db.query(Asset).filter(Asset.id.in_(asset_ids)).all()
        asset_map = {a.id: a for a in assets}

        # Delete associated evidence first (before positions to avoid FK violations)
        self.db.execute(
            delete(PositionEvidence).where(
                PositionEvidence.politician_id == politician_id
            )
        )
        self.db.flush()

        # Delete existing inferred positions for this politician
        self.db.execute(
            delete(InferredPosition).where(
                InferredPosition.politician_id == politician_id
            )
        )
        self.db.flush()

        positions: list[InferredPosition] = []
        for asset_id in asset_ids:
            asset = asset_map.get(asset_id)
            if not asset:
                continue
            pos = self.infer_positions_for_ticker(
                politician_id, asset.ticker, asset.company_name
            )
            if pos:
                positions.append(pos)

        self.db.commit()
        positions.sort(key=lambda p: p.confidence_score, reverse=True)
        return positions

    def get_positions(self, politician_id: int) -> list[InferredPosition]:
        """Read inferred positions for a politician."""
        return (
            self.db.query(InferredPosition)
            .filter(InferredPosition.politician_id == politician_id)
            .order_by(InferredPosition.confidence_score.desc())
            .all()
        )

    def get_positions_with_evidence(
        self, politician_id: int, ticker: str
    ) -> dict | None:
        """Get position with full evidence detail and explanation."""
        position = (
            self.db.query(InferredPosition)
            .filter(
                InferredPosition.politician_id == politician_id,
                InferredPosition.ticker == ticker,
            )
            .first()
        )
        if not position:
            return None

        evidence_records = (
            self.db.query(PositionEvidence)
            .filter(
                PositionEvidence.politician_id == politician_id,
                PositionEvidence.ticker == ticker,
            )
            .order_by(PositionEvidence.evidence_date.desc())
            .all()
        )

        evidence_list = [
            {
                "evidence_type": e.evidence_type,
                "evidence_weight": float(e.evidence_weight),
                "evidence_date": e.evidence_date.isoformat(),
                "disclosure_id": e.disclosure_id,
                "metadata": e.metadata_json,
            }
            for e in evidence_records
        ]

        explanation = self._build_explanation(position, evidence_records)

        return {
            "ticker": position.ticker,
            "company_name": position.company_name,
            "status": position.status,
            "confidence": position.confidence_score,
            "first_seen": position.first_seen.isoformat() if position.first_seen else None,
            "last_seen": position.last_seen.isoformat() if position.last_seen else None,
            "buy_count": position.buy_count,
            "sell_count": position.sell_count,
            "last_transaction_type": position.last_transaction_type,
            "supporting_disclosures": position.supporting_disclosures,
            "evidence": evidence_list,
            "explanation": explanation,
            "algorithm_version": position.algorithm_version,
            "recency_score": position.recency_score,
            "buy_frequency_score": position.buy_frequency_score,
            "sell_activity_score": position.sell_activity_score,
            "latest_signal_score": position.latest_signal_score,
            "persistence_score": position.persistence_score,
            "confidence_breakdown": position.confidence_breakdown,
        }

    def _get_asset_id(self, ticker: str) -> int | None:
        asset = self.db.query(Asset).filter(Asset.ticker == ticker.upper()).first()
        return asset.id if asset else None

    def _generate_evidence(
        self,
        politician_id: int,
        ticker: str,
        trades: list[Trade],
    ) -> list[PositionEvidence]:
        """Generate evidence records from disclosure history."""
        evidence_records: list[PositionEvidence] = []
        today = date.today()

        # Track unique buy dates for REPEATED_BUYING
        buy_dates: list[date] = []

        for trade in trades:
            is_buy = trade.transaction_type == TransactionType.buy
            is_sell = trade.transaction_type in (
                TransactionType.sell,
                TransactionType.partial_sale,
            )

            if is_buy:
                buy_dates.append(trade.transaction_date)
                evidence_records.append(
                    PositionEvidence(
                        politician_id=politician_id,
                        ticker=ticker,
                        evidence_type="BUY_DISCLOSURE",
                        evidence_weight=Decimal("10"),
                        evidence_date=trade.transaction_date,
                        disclosure_id=trade.id,
                    )
                )
            elif is_sell:
                evidence_records.append(
                    PositionEvidence(
                        politician_id=politician_id,
                        ticker=ticker,
                        evidence_type="SELL_DISCLOSURE",
                        evidence_weight=Decimal("-10"),
                        evidence_date=trade.transaction_date,
                        disclosure_id=trade.id,
                    )
                )
            elif trade.transaction_type == TransactionType.exchange:
                evidence_records.append(
                    PositionEvidence(
                        politician_id=politician_id,
                        ticker=ticker,
                        evidence_type="EXCHANGE_DISCLOSURE",
                        evidence_weight=Decimal("0"),
                        evidence_date=trade.transaction_date,
                        disclosure_id=trade.id,
                    )
                )

        # RECENT_ACTIVITY — any trade within 90 days
        if trades:
            last_trade_date = max(t.transaction_date for t in trades)
            if _days_between(last_trade_date, today) <= 90:
                evidence_records.append(
                    PositionEvidence(
                        politician_id=politician_id,
                        ticker=ticker,
                        evidence_type="RECENT_ACTIVITY",
                        evidence_weight=Decimal("15"),
                        evidence_date=last_trade_date,
                    )
                )

        # REPEATED_BUYING — 3+ buys on different dates
        unique_buy_dates = sorted(set(buy_dates))
        if len(unique_buy_dates) >= 3:
            evidence_records.append(
                PositionEvidence(
                    politician_id=politician_id,
                    ticker=ticker,
                    evidence_type="REPEATED_BUYING",
                    evidence_weight=Decimal("20"),
                    evidence_date=unique_buy_dates[-1],
                    metadata_json={"unique_buy_dates": [d.isoformat() for d in unique_buy_dates]},
                )
            )

        # LONG_TERM_ACTIVITY — activity spanning 2+ years
        if trades:
            first_date = min(t.transaction_date for t in trades)
            last_date = max(t.transaction_date for t in trades)
            if (last_date - first_date).days >= 730:
                evidence_records.append(
                    PositionEvidence(
                        politician_id=politician_id,
                        ticker=ticker,
                        evidence_type="LONG_TERM_ACTIVITY",
                        evidence_weight=Decimal("15"),
                        evidence_date=last_date,
                        metadata_json={
                            "first_date": first_date.isoformat(),
                            "last_date": last_date.isoformat(),
                            "span_days": (last_date - first_date).days,
                        },
                    )
                )

        return evidence_records

    def _compute_confidence(
        self,
        trades: list[Trade],
        evidence: list[PositionEvidence],
    ) -> dict:
        """Compute confidence score with component breakdown."""
        today = date.today()

        buys = sum(1 for t in trades if t.transaction_type == TransactionType.buy)
        sells = sum(
            1
            for t in trades
            if t.transaction_type in (TransactionType.sell, TransactionType.partial_sale)
        )

        last_date = max(t.transaction_date for t in trades) if trades else today
        first_date = min(t.transaction_date for t in trades) if trades else today
        days_since_last = _days_between(last_date, today)

        last_trade = max(trades, key=lambda t: t.transaction_date) if trades else None
        last_tx_type = last_trade.transaction_type.value if last_trade else None

        recency = _compute_recency_score(days_since_last)
        buy_freq = _compute_buy_frequency_score(buys)
        sell_act = _compute_sell_activity_score(sells)
        latest_sig = _compute_latest_signal_score(last_tx_type)
        persist = _compute_persistence_score(first_date, last_date)

        raw_score = recency + buy_freq + sell_act + latest_sig + persist
        normalized = max(0, min(100, raw_score))

        return {
            "recency_score": recency,
            "buy_frequency_score": buy_freq,
            "sell_activity_score": sell_act,
            "latest_signal_score": latest_sig,
            "persistence_score": persist,
            "confidence_score": normalized,
            "last_transaction_type": last_tx_type,
            "days_since_last": days_since_last,
        }

    def _save_inferred_position(
        self,
        politician_id: int,
        ticker: str,
        company_name: str,
        scoring: dict,
        trades: list[Trade],
        evidence: list[PositionEvidence],
    ) -> InferredPosition:
        """Upsert inferred position and persist evidence."""
        today = date.today()
        now = datetime.now(timezone.utc)

        first_date = min(t.transaction_date for t in trades) if trades else None
        last_date = max(t.transaction_date for t in trades) if trades else None
        buys = sum(1 for t in trades if t.transaction_type == TransactionType.buy)
        sells = sum(
            1
            for t in trades
            if t.transaction_type in (TransactionType.sell, TransactionType.partial_sale)
        )

        status = _derive_status(
            scoring["confidence_score"],
            sells,
            scoring["days_since_last"],
        )

        # Build evidence summary for JSON storage
        evidence_summary = {
            "evidence_types": list({e.evidence_type for e in evidence}),
            "total_evidence_count": len(evidence),
            "component_scores": {
                "recency": scoring["recency_score"],
                "buy_frequency": scoring["buy_frequency_score"],
                "sell_activity": scoring["sell_activity_score"],
                "latest_signal": scoring["latest_signal_score"],
                "persistence": scoring["persistence_score"],
            },
        }

        # Confidence breakdown for explainability
        confidence_breakdown = {
            "raw_score": scoring["recency_score"] + scoring["buy_frequency_score"] + scoring["sell_activity_score"] + scoring["latest_signal_score"] + scoring["persistence_score"],
            "normalized_score": scoring["confidence_score"],
            "component_scores": {
                "recency": scoring["recency_score"],
                "buy_frequency": scoring["buy_frequency_score"],
                "sell_activity": scoring["sell_activity_score"],
                "latest_signal": scoring["latest_signal_score"],
                "persistence": scoring["persistence_score"],
            },
            "data_points": {
                "total_trades": len(trades),
                "buy_count": buys,
                "sell_count": sells,
                "days_since_last": scoring["days_since_last"],
                "first_seen": first_date.isoformat() if first_date else None,
                "last_seen": last_date.isoformat() if last_date else None,
            },
            "algorithm_version": ALGORITHM_VERSION,
        }

        # Delete old evidence for this politician × ticker
        # (must happen before position delete to avoid FK violation on position_id)
        self.db.execute(
            delete(PositionEvidence).where(
                PositionEvidence.politician_id == politician_id,
                PositionEvidence.ticker == ticker,
            )
        )
        self.db.flush()

        # Delete existing position for this politician × ticker
        existing = (
            self.db.query(InferredPosition)
            .filter(
                InferredPosition.politician_id == politician_id,
                InferredPosition.ticker == ticker,
            )
            .first()
        )
        if existing:
            self.db.delete(existing)
            self.db.flush()

        position = InferredPosition(
            politician_id=politician_id,
            ticker=ticker,
            company_name=company_name,
            status=status,
            confidence_score=scoring["confidence_score"],
            algorithm_version=ALGORITHM_VERSION,
            recency_score=scoring["recency_score"],
            buy_frequency_score=scoring["buy_frequency_score"],
            sell_activity_score=scoring["sell_activity_score"],
            latest_signal_score=scoring["latest_signal_score"],
            persistence_score=scoring["persistence_score"],
            first_seen=first_date,
            last_seen=last_date,
            buy_count=buys,
            sell_count=sells,
            last_transaction_type=scoring["last_transaction_type"],
            supporting_disclosures=len(trades),
            evidence_summary=evidence_summary,
            confidence_breakdown=confidence_breakdown,
            recalculated_at=now,
        )
        self.db.add(position)
        self.db.flush()

        # Save evidence records
        for e in evidence:
            e.position_id = position.id
            self.db.add(e)
        self.db.flush()

        return position

    def _build_explanation(
        self,
        position: InferredPosition,
        evidence: list[PositionEvidence],
    ) -> dict:
        """Build human-readable explanation for the position."""
        why_active: list[str] = []
        why_not: list[str] = []

        if position.buy_count > 0:
            why_active.append(f"{position.buy_count} buy disclosure(s)")
        if position.sell_count > 0:
            why_not.append(f"{position.sell_count} sell disclosure(s)")

        if position.last_seen:
            days = _days_between(position.last_seen, date.today())
            if days <= 30:
                why_active.append(f"Last activity {days} days ago")
            elif days <= 90:
                why_active.append(f"Last activity {days} days ago")
            elif days <= 180:
                why_active.append(f"Last activity {days} days ago")
            elif days <= 365:
                why_active.append(f"Last activity {days} days ago (fading)")
            else:
                why_not.append(f"Last activity {days} days ago (stale)")

        if position.last_transaction_type == "buy":
            why_active.append("Latest action was BUY")
        elif position.last_transaction_type in ("sell", "partial_sale"):
            why_not.append("Latest action was SELL")

        if position.first_seen and position.last_seen:
            span = (position.last_seen - position.first_seen).days
            if span >= 730:
                why_active.append(
                    f"Activity observed since {position.first_seen.isoformat()}"
                )

        evidence_types = {e.evidence_type for e in evidence}
        if "REPEATED_BUYING" in evidence_types:
            why_active.append("Repeated buying pattern detected")
        if "LONG_TERM_ACTIVITY" in evidence_types:
            why_active.append("Long-term activity pattern detected")

        return {"why_active": why_active, "why_not": why_not}
