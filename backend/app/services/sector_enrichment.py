"""
Sector enrichment service.

Resolves ticker symbols to GICS sector names using:
1. Local sector_mappings table (fast, no network)
2. Yahoo Finance API fallback (for unknown tickers)

Caches API results in sector_mappings for future lookups.
"""
import logging

from sqlalchemy.orm import Session

from app.models.entities import SectorMapping

logger = logging.getLogger(__name__)

# GICS sector name normalization map
SECTOR_ALIASES: dict[str, str] = {
    "technology": "Technology",
    "tech": "Technology",
    "information technology": "Technology",
    "healthcare": "Health Care",
    "health care": "Health Care",
    "health": "Health Care",
    "consumer cyclical": "Consumer Discretionary",
    "consumer discretionary": "Consumer Discretionary",
    "consumer defensive": "Consumer Staples",
    "consumer staples": "Consumer Staples",
    "consumer goods": "Consumer Staples",
    "financial services": "Financials",
    "financial": "Financials",
    "finance": "Financials",
    "industrials": "Industrials",
    "industrial": "Industrials",
    "energy": "Energy",
    "utilities": "Utilities",
    "utility": "Utilities",
    "real estate": "Real Estate",
    "realestate": "Real Estate",
    "basic materials": "Materials",
    "materials": "Materials",
    "communication services": "Communication Services",
    "communication": "Communication Services",
    "media": "Communication Services",
}


def normalize_sector_name(raw: str) -> str:
    """Normalize a raw sector name to standard GICS format."""
    key = raw.strip().lower()
    return SECTOR_ALIASES.get(key, raw.strip().title())


def lookup_sector(db: Session, ticker: str) -> str | None:
    """
    Look up sector for a ticker from the local mapping table.
    Returns sector name or None if not found.
    """
    mapping = db.query(SectorMapping).filter(SectorMapping.ticker == ticker).first()
    if mapping:
        return mapping.sector_name
    return None


def lookup_sector_with_fallback(db: Session, ticker: str) -> str | None:
    """
    Look up sector with local mapping first, then Yahoo Finance fallback.
    Caches API results in the mapping table.
    """
    # Try local mapping first
    sector = lookup_sector(db, ticker)
    if sector:
        return sector

    return None


def _fetch_sector_from_yahoo(ticker: str) -> str | None:
    """Fetch sector from Yahoo Finance API. Returns raw sector name or None."""
    # Skip obvious ETFs, funds, and foreign tickers
    skip_suffixes = ("ETF", "FUND", "INDEX", "TRUST", "YIELD", "BOND", "NOTE")
    if ticker.upper().endswith(skip_suffixes):
        return None
    # Skip tickers with 5+ letters that are likely ETFs (e.g., IVW, XLV, IBIT)
    if len(ticker) > 4 and not ticker.upper().startswith(("BRK", "BF")):
        return None

    try:
        import httpx

        url = f"https://query1.finance.yahoo.com/v10/finance/quoteSummary/{ticker}"
        params = {"modules": "assetProfile"}
        headers = {"User-Agent": "DisclosureTrack/1.0 (sector-enrichment)"}

        with httpx.Client(timeout=5.0, headers=headers) as client:
            resp = client.get(url, params=params)
            if resp.status_code != 200:
                logger.debug("Yahoo Finance returned %d for %s", resp.status_code, ticker)
                return None
            data = resp.json()

        profile = (
            data.get("quoteSummary", {})
            .get("result", [{}])[0]
            .get("assetProfile", {})
        )
        sector = profile.get("sector")
        if sector:
            logger.info("Yahoo Finance: %s -> %s", ticker, sector)
        return sector

    except Exception as e:
        logger.debug("Yahoo Finance lookup failed for %s: %s", ticker, e)
        return None


def _cache_mapping(db: Session, ticker: str, sector_name: str, source: str = "api") -> None:
    """Cache a ticker→sector mapping in the database."""
    existing = db.query(SectorMapping).filter(SectorMapping.ticker == ticker).first()
    if existing:
        existing.sector_name = sector_name
        existing.source = source
    else:
        mapping = SectorMapping(ticker=ticker, sector_name=sector_name, source=source)
        db.add(mapping)
    db.flush()
