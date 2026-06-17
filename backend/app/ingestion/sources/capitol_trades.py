"""
CapitolTrades API source — trades.telep.io

Fetches congressional stock trades from both House and Senate.
Free JSON API, no auth required, 10K+ trades available.
"""

import logging
import re
import time
from datetime import date, datetime

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

logger = logging.getLogger(__name__)

CAPITOL_TRADES_URL = "https://trades.telep.io/api/trades"

TYPE_MAP = {
    "purchase": "buy",
    "sale (full)": "sell",
    "sale (partial)": "partial_sale",
    "sale": "sell",
    "exchange": "exchange",
    "gift": "exchange",
    "receive": "buy",
}


def slugify_name(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower().strip())
    return slug.strip("-")


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def parse_amount_range(amount_text: str | None) -> tuple[int | None, int | None]:
    """Parse '$1,001 - $15,000' style ranges into min/max integers."""
    if not amount_text:
        return None, None
    nums = re.findall(r"[\d,]+", amount_text.replace("$", ""))
    if not nums:
        return None, None
    values = [int(n.replace(",", "")) for n in nums]
    if len(values) == 1:
        return values[0], values[0]
    return values[0], values[1]


class CapitolTradesSource:
    def __init__(
        self,
        url: str = CAPITOL_TRADES_URL,
        rate_limit_seconds: float = 0.5,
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

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=4),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.HTTPStatusError)),
        before_sleep=lambda rs: logger.warning(
            "CapitolTrades retry %d/3: %s", rs.attempt_number, rs.outcome.exception()
        ),
        reraise=True,
    )
    def _fetch_json(self, params: dict) -> dict:
        """Fetch JSON from CapitolTrades API with retry."""
        self._throttle()
        headers = {"User-Agent": self.user_agent, "Accept": "application/json"}
        with httpx.Client(timeout=60.0, headers=headers, follow_redirects=True) as client:
            resp = client.get(self.url, params=params)
            resp.raise_for_status()
            return resp.json()

    def fetch_transactions(self, limit: int | None = None) -> list[dict]:
        """Fetch trades from CapitolTrades API, normalized to our pipeline format."""
        params = {}
        if limit:
            params["per_page"] = min(limit, 100)

        try:
            data = self._fetch_json(params)
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code if exc.response is not None else None
            logger.warning(
                "CapitolTrades fetch failed with HTTP %s; treating as empty.",
                status,
            )
            return []
        except httpx.RequestError as exc:
            logger.warning("CapitolTrades network error: %s", exc)
            return []

        raw_trades = data.get("trades", [])
        if not isinstance(raw_trades, list):
            logger.error("Unexpected CapitolTrades response shape: %s", type(data))
            return []

        if limit and len(raw_trades) > limit:
            raw_trades = raw_trades[:limit]

        normalized = []
        for row in raw_trades:
            norm = self.normalize_row(row)
            if norm:
                normalized.append(norm)

        logger.info(
            "CapitolTrades: fetched %d raw, normalized %d",
            len(raw_trades),
            len(normalized),
        )
        return normalized

    def fetch_page(self, page: int = 1, per_page: int = 100) -> dict:
        """Fetch a single page and return normalized trades with metadata.

        Returns:
            {
                "trades": [normalized_rows...],
                "page": int,
                "total_pages": int,
                "raw_count": int,
            }
        """
        params = {"page": page, "per_page": per_page}
        try:
            data = self._fetch_json(params)
        except (httpx.HTTPStatusError, httpx.RequestError) as exc:
            logger.warning("CapitolTrades page %d failed: %s", page, exc)
            return {"trades": [], "page": page, "total_pages": 1, "raw_count": 0}

        raw_trades = data.get("trades", [])
        if not isinstance(raw_trades, list):
            logger.error("Unexpected CapitolTrades response shape: %s", type(data))
            return {"trades": [], "page": page, "total_pages": 1, "raw_count": 0}

        normalized = []
        for row in raw_trades:
            norm = self.normalize_row(row)
            if norm:
                normalized.append(norm)

        total_pages = data.get("pages", 1)
        logger.info(
            "CapitolTrades page %d/%d: %d raw, %d normalized",
            page, total_pages, len(raw_trades), len(normalized),
        )
        return {
            "trades": normalized,
            "page": page,
            "total_pages": total_pages,
            "raw_count": len(raw_trades),
        }

    def fetch_all_pages(self, max_pages: int = 50) -> list[dict]:
        """Fetch all available trades by paginating through the API."""
        all_rows: list[dict] = []
        page = 1
        per_page = 100

        while page <= max_pages:
            params = {"page": page, "per_page": per_page}

            try:
                data = self._fetch_json(params)
            except (httpx.HTTPStatusError, httpx.RequestError) as exc:
                logger.warning("CapitolTrades page %d failed: %s", page, exc)
                break

            raw_trades = data.get("trades", [])
            if not raw_trades:
                break

            for row in raw_trades:
                norm = self.normalize_row(row)
                if norm:
                    all_rows.append(norm)

            total_pages = data.get("pages", 1)
            logger.info("CapitolTrades page %d/%d: %d trades", page, total_pages, len(raw_trades))

            if page >= total_pages:
                break
            page += 1

        logger.info("CapitolTrades: total normalized %d trades across %d pages", len(all_rows), page)
        return all_rows

    def normalize_row(self, row: dict) -> dict | None:
        """Normalize a CapitolTrades API row to pipeline format."""
        name = row.get("politician_name")
        ticker = (row.get("ticker") or "").strip().upper()

        if not name:
            return None

        # Skip rows with no usable ticker
        if not ticker or ticker in ("--", "N/A", ""):
            return None

        # Map transaction type
        tx_type_raw = (row.get("transaction_type") or "").strip().lower()
        transaction_type = TYPE_MAP.get(tx_type_raw)
        if not transaction_type:
            logger.debug("Skipping unknown tx type: %s", tx_type_raw)
            return None

        # Parse dates
        tx_date = parse_date(row.get("transaction_date"))
        disc_date = parse_date(row.get("disclosure_date"))
        if not tx_date or not disc_date:
            return None

        # Parse amount from text (API returns null for amount_min/max)
        amount_min, amount_max = parse_amount_range(row.get("amount_text"))
        est = None
        if amount_min and amount_max:
            est = (amount_min + amount_max) // 2

        # Build person type and title from chamber
        chamber = (row.get("chamber") or "").lower()
        if chamber == "senate":
            person_type = "politician"
            title = "Senator"
            org_name = "U.S. Senate"
        elif chamber == "house":
            person_type = "politician"
            title = "Representative"
            org_name = "U.S. House of Representatives"
        else:
            person_type = "politician"
            title = None
            org_name = "U.S. Congress"

        state = row.get("state")
        party = row.get("party")

        # Filing external ID from doc_id
        doc_id = row.get("doc_id", "")

        return {
            "individual_slug": slugify_name(name),
            "full_name": name,
            "person_type": person_type,
            "title": title,
            "organization_name": org_name,
            "state": state,
            "party": party,
            "ticker": ticker,
            "company_name": row.get("asset_name") or ticker,
            "transaction_type": transaction_type,
            "transaction_date": tx_date,
            "disclosure_date": disc_date,
            "amount_min": amount_min,
            "amount_max": amount_max,
            "estimated_value": est,
            "source_url": row.get("filing_url"),
            "filing_external_id": f"capitol-trades-{doc_id}-{ticker}-{tx_date}",
            "filing_type": "PTR",
            "source": "capitol_trades",
            "raw_payload": row,
            "owner": None,
        }
