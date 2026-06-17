"""
External price provider abstraction with Alpha Vantage support.
Uses httpx (already in requirements.txt) instead of requests.

STATUS: Intentionally retained for future implementation.
This module is not currently imported by any production code.
It will be wired into the analytics pipeline when real-time price data is needed.
Requires ALPHA_VANTAGE_API_KEY environment variable for production use.
"""

import logging
from datetime import date
from decimal import Decimal

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models.entities import Asset, PriceHistory

logger = logging.getLogger(__name__)


class PriceProvider:
    """Base interface for price data providers."""

    def fetch_current_price(self, ticker: str) -> Decimal | None:
        raise NotImplementedError

    def fetch_price_on(self, ticker: str, target_date: date) -> Decimal | None:
        raise NotImplementedError


class AlphaVantageProvider(PriceProvider):
    """
    Free-tier Alpha Vantage integration.
    Rate limit: 5 calls/min, 500 calls/day.
    Set ALPHA_VANTAGE_API_KEY in .env.
    """

    BASE_URL = "https://www.alphavantage.co/query"

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or getattr(settings, "alpha_vantage_api_key", None)

    def fetch_current_price(self, ticker: str) -> Decimal | None:
        if not self.api_key:
            logger.warning("ALPHA_VANTAGE_API_KEY not set, using fallback pricing")
            return None
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(
                    self.BASE_URL,
                    params={
                        "function": "GLOBAL_QUOTE",
                        "symbol": ticker,
                        "apikey": self.api_key,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
            price_str = data.get("Global Quote", {}).get("05. price")
            if price_str:
                return Decimal(str(price_str))
            logger.warning("No price data for %s: %s", ticker, data)
            return None
        except Exception as e:
            logger.warning("Alpha Vantage fetch failed for %s: %s", ticker, e)
            return None

    def fetch_price_on(self, ticker: str, target_date: date) -> Decimal | None:
        if not self.api_key:
            return None
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(
                    self.BASE_URL,
                    params={
                        "function": "TIME_SERIES_DAILY",
                        "symbol": ticker,
                        "apikey": self.api_key,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
            series = data.get("Time Series (Daily)", {})
            target_str = target_date.isoformat()
            if target_str in series:
                return Decimal(series[target_str]["4. close"])
            for d_str in sorted(series.keys(), reverse=True):
                if d_str <= target_str:
                    return Decimal(series[d_str]["4. close"])
            return None
        except Exception as e:
            logger.warning("Alpha Vantage history fetch failed for %s: %s", ticker, e)
            return None


def get_current_price(db: Session, asset_id: int) -> Decimal | None:
    """Get most recent price from PriceHistory for an asset."""
    latest = (
        db.query(PriceHistory.close_price)
        .filter(PriceHistory.asset_id == asset_id)
        .order_by(PriceHistory.price_date.desc())
        .first()
    )
    return latest[0] if latest else None


def refresh_price_from_provider(
    db: Session, asset: Asset, provider: PriceProvider | None = None
) -> Decimal | None:
    """Fetch latest price from external provider and store in PriceHistory."""
    prov = provider or AlphaVantageProvider()
    price = prov.fetch_current_price(asset.ticker)
    if price is not None:
        today = date.today()
        existing = (
            db.query(PriceHistory.id)
            .filter(
                PriceHistory.asset_id == asset.id,
                PriceHistory.price_date == today,
            )
            .first()
        )
        if not existing:
            db.add(
                PriceHistory(
                    asset_id=asset.id,
                    price_date=today,
                    close_price=price,
                    volume=None,
                )
            )
            db.commit()
        return price
    return get_current_price(db, asset.id)
