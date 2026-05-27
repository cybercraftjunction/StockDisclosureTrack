"""
House Stock Watcher public JSON feed (third-party aggregation of House PTR disclosures).
Source: https://housestockwatcher.com/ — data file updated daily on S3.
"""

import logging
import re
import time
from datetime import date, datetime
from decimal import Decimal

import httpx

logger = logging.getLogger(__name__)

HOUSE_TRANSACTIONS_URL = (
    "https://house-stock-watcher-data.s3-us-west-2.amazonaws.com/data/all_transactions.json"
)

TYPE_MAP = {
    "purchase": "buy",
    "buy": "buy",
    "sale": "sell",
    "sell": "sell",
    "sale (partial)": "partial_sale",
    "partial sale": "partial_sale",
    "exchange": "exchange",
}


def slugify_name(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower().strip())
    return slug.strip("-")


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def parse_amount_range(amount: str | None) -> tuple[Decimal | None, Decimal | None]:
    """Parse '$1,001 - $15,000' style ranges."""
    if not amount:
        return None, None
    nums = re.findall(r"[\d,]+", amount.replace("$", ""))
    if not nums:
        return None, None
    values = [Decimal(n.replace(",", "")) for n in nums]
    if len(values) == 1:
        return values[0], values[0]
    return values[0], values[1]


class HouseStockWatcherSource:
    def __init__(
        self,
        url: str = HOUSE_TRANSACTIONS_URL,
        rate_limit_seconds: float = 1.0,
        user_agent: str = "DisclosureTrack/1.0 (transparency@disclosuretrack.local)",
    ):
        self.url = url
        self.rate_limit_seconds = rate_limit_seconds
        self.user_agent = user_agent
        self._last_request = 0.0

    def _throttle(self) -> None:
        elapsed = time.time() - self._last_request
        if elapsed < self.rate_limit_seconds:
            time.sleep(self.rate_limit_seconds - elapsed)
        self._last_request = time.time()

    def fetch_transactions(self, limit: int | None = None) -> list[dict]:
        self._throttle()
        headers = {"User-Agent": self.user_agent, "Accept": "application/json"}
        try:
            with httpx.Client(timeout=120.0, headers=headers, follow_redirects=True) as client:
                resp = client.get(self.url)
                resp.raise_for_status()
                rows = resp.json()
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code if exc.response is not None else None
            if status in (401, 403, 404):
                logger.warning(
                    "House Stock Watcher fetch failed with HTTP %s for %s; "
                    "treating as empty result so the rest of the pipeline can continue.",
                    status,
                    self.url,
                )
                return []
            raise
        if not isinstance(rows, list):
            logger.error("Unexpected House JSON shape: %s", type(rows))
            return []
        if limit:
            rows = rows[-limit:] if limit < len(rows) else rows
        return [self.normalize_row(r) for r in rows if self.normalize_row(r)]

    def normalize_row(self, row: dict) -> dict | None:
        name = row.get("representative") or row.get("senator")
        ticker = (row.get("ticker") or "").strip().upper()
        if not name or not ticker or ticker in ("--", "N/A", ""):
            return None

        tx_type_raw = (row.get("type") or "").strip().lower()
        transaction_type = TYPE_MAP.get(tx_type_raw)
        if not transaction_type:
            return None

        tx_date = parse_date(row.get("transaction_date"))
        disc_date = parse_date(row.get("disclosure_date"))
        if not tx_date or not disc_date:
            return None

        amount_min, amount_max = parse_amount_range(row.get("amount"))
        est = None
        if amount_min and amount_max:
            est = (amount_min + amount_max) / 2

        district = row.get("district") or ""
        state = district[:2] if len(district) >= 2 else None

        return {
            "individual_slug": slugify_name(name),
            "full_name": name,
            "person_type": "politician",
            "title": "Representative",
            "organization_name": "U.S. House of Representatives",
            "state": state,
            "party": None,
            "ticker": ticker,
            "company_name": row.get("asset_description") or ticker,
            "transaction_type": transaction_type,
            "transaction_date": tx_date,
            "disclosure_date": disc_date,
            "amount_min": amount_min,
            "amount_max": amount_max,
            "estimated_value": est,
            "source_url": row.get("ptr_link") or row.get("pdf_url"),
            "filing_external_id": f"house-{slugify_name(name)}-{ticker}-{tx_date}-{tx_type_raw}",
            "filing_type": "PTR",
            "source": "house_stock_watcher",
            "raw_payload": None,
            "owner": row.get("owner"),
        }
