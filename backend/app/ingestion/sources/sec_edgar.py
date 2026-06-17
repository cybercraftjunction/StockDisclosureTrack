"""
SEC EDGAR — official data.sec.gov API for insider Form 4 filings.
https://www.sec.gov/os/webmaster-faq#developers
"""

import logging
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime
from decimal import Decimal

import httpx

logger = logging.getLogger(__name__)

SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
COMPANY_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"

# Seed insiders mapped to company CIKs (expand via config)
DEFAULT_INSIDER_CIKS: dict[str, tuple[str, str, str]] = {
    "tim-cook": ("0000320193", "AAPL", "Apple Inc."),
    "satya-nadella": ("0000789019", "MSFT", "Microsoft Corporation"),
}


class SecEdgarSource:
    """Fetches recent Form 4 filings from SEC EDGAR for configured insiders."""

    def __init__(
        self,
        user_agent: str,
        rate_limit_seconds: float = 0.15,
        insider_map: dict[str, tuple[str, str, str]] | None = None,
    ):
        if not user_agent or "@" not in user_agent:
            raise ValueError(
                "SEC requires User-Agent with contact email. Set SEC_USER_AGENT in .env"
            )
        self.user_agent = user_agent
        self.rate_limit_seconds = rate_limit_seconds
        self.insider_map = insider_map or DEFAULT_INSIDER_CIKS
        self._last_request = 0.0

    def _throttle(self) -> None:
        elapsed = time.time() - self._last_request
        if elapsed < self.rate_limit_seconds:
            time.sleep(self.rate_limit_seconds - elapsed)
        self._last_request = time.time()

    def _client(self) -> httpx.Client:
        return httpx.Client(
            timeout=60.0,
            headers={"User-Agent": self.user_agent, "Accept-Encoding": "gzip, deflate"},
            follow_redirects=True,
        )

    def fetch_recent_form4(
        self, individual_slug: str, limit: int = 10
    ) -> list[dict]:
        if individual_slug not in self.insider_map:
            logger.warning("No CIK mapping for insider: %s", individual_slug)
            return []
        cik, default_ticker, company_name = self.insider_map[individual_slug]
        cik_padded = cik.zfill(10)

        try:
            self._throttle()
            with self._client() as client:
                resp = client.get(SUBMISSIONS_URL.format(cik=cik_padded))
                resp.raise_for_status()
                data = resp.json()
        except Exception as e:
            logger.error("SEC EDGAR fetch failed for %s: %s", individual_slug, e)
            return []

        recent = data.get("filings", {}).get("recent", {})
        forms = recent.get("form", [])
        accession_numbers = recent.get("accessionNumber", [])
        filing_dates = recent.get("filingDate", [])
        primary_docs = recent.get("primaryDocument", [])

        records: list[dict] = []
        for i, form in enumerate(forms):
            if form != "4":
                continue
            if len(records) >= limit:
                break
            accession = accession_numbers[i].replace("-", "")
            disc_date = parse_iso_date(filing_dates[i])
            if not disc_date:
                continue
            doc_url = (
                f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession}/{primary_docs[i]}"
            )
            tx = self._parse_form4_xml(client=None, accession=accession_numbers[i], cik=cik, doc_url=doc_url)
            records.append(
                {
                    "individual_slug": individual_slug,
                    "ticker": tx.get("ticker") or default_ticker,
                    "company_name": tx.get("company_name") or company_name,
                    "transaction_type": tx.get("transaction_type") or "sell",
                    "transaction_date": tx.get("transaction_date") or disc_date,
                    "disclosure_date": disc_date,
                    "amount_min": tx.get("amount_min"),
                    "amount_max": tx.get("amount_max"),
                    "estimated_value": tx.get("estimated_value"),
                    "shares": tx.get("shares"),
                    "source_url": doc_url,
                    "filing_external_id": f"sec4-{cik}-{accession_numbers[i]}",
                    "filing_type": "4",
                    "source": "sec_edgar",
                    "sector_name": "Technology",
                }
            )
        return records

    def _parse_form4_xml(
        self,
        client: httpx.Client | None,
        accession: str,
        cik: str,
        doc_url: str,
    ) -> dict:
        """Best-effort parse of Form 4 XML; returns partial trade fields."""
        self._throttle()
        try:
            with self._client() as c:
                r = c.get(doc_url)
                if r.status_code != 200:
                    return {}
                root = ET.fromstring(r.text)
        except Exception as e:
            logger.debug("Form 4 XML parse skip %s: %s", accession, e)
            return {}

        ns = {"": ""}
        tx_date = None
        shares = None
        price = None
        code = None
        ticker = None

        for tag in root.iter():
            local = tag.tag.split("}")[-1] if "}" in tag.tag else tag.tag
            if local == "transactionDate" and tag.text and not tx_date:
                tx_date = parse_iso_date(tag.text[:10])
            if local == "transactionShares" and tag.text:
                shares = Decimal(tag.text)
            if local == "transactionPricePerShare" and tag.text:
                price = Decimal(tag.text)
            if local == "transactionCode" and tag.text:
                code = tag.text.strip()
            if local == "issuerTradingSymbol" and tag.text:
                ticker = tag.text.strip().upper()

        tx_type = "sell"
        if code in ("P", "A"):
            tx_type = "buy"
        elif code == "S":
            tx_type = "sell"

        est = None
        if shares and price:
            est = shares * price

        return {
            "transaction_date": tx_date,
            "transaction_type": tx_type,
            "shares": shares,
            "estimated_value": est,
            "amount_min": est,
            "amount_max": est,
            "ticker": ticker,
        }


def parse_iso_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
