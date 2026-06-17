"""
CapitolExposed API source — www.capitolexposed.com

Fetches congressional stock trades from both House and Senate.
Free JSON API, no auth required (rate-limited by IP), 32K+ trades available.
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

CAPITOL_EXPOSED_BASE_URL = "https://www.capitolexposed.com/api/v1"
CAPITOL_EXPOSED_TRADES_URL = f"{CAPITOL_EXPOSED_BASE_URL}/trades"
CAPITOL_EXPOSED_MEMBER_TRADES_URL = f"{CAPITOL_EXPOSED_BASE_URL}/members/{{slug}}/trades"

TYPE_MAP = {
    "purchase": "buy",
    "sale": "sell",
    "exchange": "exchange",
    "gift": "exchange",
    "receive": "buy",
}

HOUSE_CLERK_URL_PATTERN = re.compile(
    r"(https?://disclosures-clerk\.house\.gov/public_disc/ptr-pdfs/\d{4}/\d+\.pdf)",
    re.IGNORECASE,
)

LOCAL_PATH_PATTERN = re.compile(
    r"[Ee]:\\.*?ptr-pdfs[/\\](\d{4})[/\\](\d+\.pdf)",
    re.IGNORECASE,
)


def slugify_name(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower().strip())
    return slug.strip("-")


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%m/%d/%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def parse_amount(value: str | None) -> int | None:
    if not value:
        return None
    value = str(value).replace(",", "").strip()
    try:
        return int(value)
    except ValueError:
        return None


def normalize_source_url(raw_url: str | None) -> str | None:
    """Normalize CapitolExposed source_url to House Clerk HTTP URL.

    CE uses two formats:
    - https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/2025/20030387.pdf (HTTP)
    - E:\\CapitolGraph\\data\\ptr-pdfs\\2025\\20030387.pdf (local path)

    We normalize to the HTTP URL format.
    """
    if not raw_url:
        return None

    http_match = HOUSE_CLERK_URL_PATTERN.search(raw_url)
    if http_match:
        return http_match.group(1)

    local_match = LOCAL_PATH_PATTERN.search(raw_url)
    if local_match:
        year, pdf_name = local_match.group(1), local_match.group(2)
        return f"https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/{year}/{pdf_name}"

    return raw_url


class CapitolExposedSource:
    def __init__(
        self,
        base_url: str = CAPITOL_EXPOSED_BASE_URL,
        rate_limit_seconds: float = 1.1,
        user_agent: str = "DisclosureTrack/1.0 (transparency@disclosuretrack.local)",
    ):
        self.base_url = base_url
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
            "CapitolExposed retry %d/3: %s", rs.attempt_number, rs.outcome.exception()
        ),
        reraise=True,
    )
    def _fetch_json(self, url: str, params: dict | None = None) -> dict:
        """Fetch JSON from CapitolExposed API with retry."""
        self._throttle()
        headers = {"User-Agent": self.user_agent, "Accept": "application/json"}
        with httpx.Client(timeout=60.0, headers=headers, follow_redirects=True) as client:
            resp = client.get(url, params=params or {})
            resp.raise_for_status()
            return resp.json()

    def fetch_all_trades(
        self,
        limit: int | None = None,
        max_pages: int = 100,
    ) -> list[dict]:
        """Fetch all trades from CapitolExposed by paginating through /api/v1/trades."""
        all_rows: list[dict] = []
        page = 1
        per_page = 100

        while page <= max_pages:
            params = {"page": page, "per_page": per_page}

            try:
                data = self._fetch_json(CAPITOL_EXPOSED_TRADES_URL, params)
            except (httpx.HTTPStatusError, httpx.RequestError) as exc:
                logger.warning("CapitolExposed page %d failed: %s", page, exc)
                break

            raw_trades = data.get("data", [])
            if not raw_trades:
                break

            for row in raw_trades:
                norm = self.normalize_row(row)
                if norm:
                    all_rows.append(norm)

            meta = data.get("meta", {})
            has_more = meta.get("has_more", False)

            logger.info(
                "CapitolExposed page %d: %d trades (total so far: %d)",
                page, len(raw_trades), len(all_rows),
            )

            if limit and len(all_rows) >= limit:
                all_rows = all_rows[:limit]
                break

            if not has_more:
                break
            page += 1

        logger.info("CapitolExposed: total normalized %d trades across %d pages", len(all_rows), page)
        return all_rows

    def fetch_member_trades(
        self,
        slug: str,
        limit: int | None = None,
        max_pages: int = 50,
    ) -> list[dict]:
        """Fetch all trades for a specific member by paginating."""
        all_rows: list[dict] = []
        page = 1
        per_page = 50

        while page <= max_pages:
            url = CAPITOL_EXPOSED_MEMBER_TRADES_URL.format(slug=slug)
            params = {"page": page, "per_page": per_page}

            try:
                data = self._fetch_json(url, params)
            except (httpx.HTTPStatusError, httpx.RequestError) as exc:
                logger.warning("CapitolExposed member %s page %d failed: %s", slug, page, exc)
                break

            raw_trades = data.get("data", [])
            if not raw_trades:
                break

            for row in raw_trades:
                row["member_slug"] = slug
                norm = self.normalize_row(row)
                if norm:
                    all_rows.append(norm)

            meta = data.get("meta", {})
            has_more = meta.get("has_more", False)

            logger.info(
                "CapitolExposed %s page %d: %d trades (total so far: %d)",
                slug, page, len(raw_trades), len(all_rows),
            )

            if limit and len(all_rows) >= limit:
                all_rows = all_rows[:limit]
                break

            if not has_more:
                break
            page += 1

        logger.info("CapitolExposed %s: total normalized %d trades", slug, len(all_rows))
        return all_rows

    def normalize_row(self, row: dict) -> dict | None:
        """Normalize a CapitolExposed API row to pipeline format."""
        name = row.get("member_name")
        slug = row.get("member_slug") or row.get("member_id", "")
        ticker = (row.get("ticker") or "").strip().upper()

        if not name:
            name = slug.replace("-", " ").title() if slug else None

        if not name:
            return None

        if not ticker or ticker in ("--", "N/A", ""):
            return None

        tx_type_raw = (row.get("transaction_type") or "").strip().lower()
        transaction_type = TYPE_MAP.get(tx_type_raw)
        if not transaction_type:
            logger.debug("Skipping unknown tx type: %s", tx_type_raw)
            return None

        tx_date = parse_date(row.get("transaction_date"))
        disc_date = parse_date(row.get("disclosure_date"))
        if not tx_date or not disc_date:
            return None

        amount_min = parse_amount(row.get("amount_min"))
        amount_max = parse_amount(row.get("amount_max"))
        est = None
        if amount_min and amount_max:
            est = (amount_min + amount_max) // 2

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

        source_url = normalize_source_url(row.get("source_url"))

        ce_id = row.get("id", "")

        return {
            "individual_slug": row.get("member_slug") or slugify_name(name),
            "full_name": name,
            "person_type": person_type,
            "title": title,
            "organization_name": org_name,
            "state": state,
            "party": party,
            "ticker": ticker,
            "company_name": row.get("asset_description") or ticker,
            "transaction_type": transaction_type,
            "transaction_date": tx_date,
            "disclosure_date": disc_date,
            "amount_min": amount_min,
            "amount_max": amount_max,
            "estimated_value": est,
            "source_url": source_url,
            "filing_external_id": f"capitol-exposed-{ce_id}",
            "filing_type": "PTR",
            "source": "capitol_exposed",
            "raw_payload": row,
            "owner": row.get("owner"),
        }
