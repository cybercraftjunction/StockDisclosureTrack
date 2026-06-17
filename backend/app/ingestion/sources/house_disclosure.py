"""
House of Representatives disclosure scraper.

Downloads the annual financial disclosure ZIP from disclosures-clerk.house.gov,
parses the XML index to find Periodic Transaction Reports (PTRs), then downloads
and parses each PTR PDF to extract transaction data.

Data source: https://disclosures-clerk.house.gov/public_disc/financial-pdfs/{year}FD.zip
"""

import io
import logging
import re
import time
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, datetime, timedelta

import httpx

logger = logging.getLogger(__name__)

HOUSE_FD_URL = "https://disclosures-clerk.house.gov/public_disc/financial-pdfs/{year}FD.zip"
HOUSE_PTR_PDF_URL = "https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/{year}/{doc_id}.pdf"

TYPE_MAP = {
    "P": "buy",
    "S": "sell",
    "S (partial)": "partial_sale",
    "E": "exchange",
    "G": "exchange",
    "X": "exchange",
    "V": "sell",
}

# Regex to extract transaction rows from PTR PDF text.
# Matches lines like: "Asset Name (TICKER) [ST] P 05/14/2026 06/05/2026 $1,001 - $15,000"
# or: "Asset Name (TICKER) S (partial) 05/15/2026 06/05/2026 $1,001 - $15,000"
PTR_ROW_RE = re.compile(
    r"(.+?)\s+"                           # asset name
    r"\(([A-Z]{1,5}(?:\.[A-Z])?)\)\s+"    # ticker in parentheses
    r"(?:\[ST\]\s+)?"                     # optional asset type code
    r"(P|S(?:\s*\(partial\))?|E|V)\s+"    # transaction type
    r"(\d{2}/\d{2}/\d{4})\s+"             # transaction date
    r"(\d{2}/\d{2}/\d{4})\s+"             # notification date
    r"\$?([\d,]+)\s*-\s*\$?([\d,]+)",     # amount range
    re.IGNORECASE,
)

# Simpler regex for lines where ticker comes after asset name without parentheses
PTR_ROW_SIMPLE_RE = re.compile(
    r"(.+?)\s+"                           # asset name
    r"(P|S(?:\s*\(partial\))?|E|V)\s+"    # transaction type
    r"(\d{2}/\d{2}/\d{4})\s+"             # transaction date
    r"(\d{2}/\d{2}/\d{4})\s+"             # notification date
    r"\$?([\d,]+)\s*-\s*\$?([\d,]+)",     # amount range
    re.IGNORECASE,
)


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


def parse_amount_range(min_str: str, max_str: str) -> tuple[int, int]:
    """Parse comma-separated number strings into integers."""
    return int(min_str.replace(",", "")), int(max_str.replace(",", ""))


def _parse_ptr_pdf_text(text: str) -> list[dict]:
    """Extract transaction rows from PTR PDF text content."""
    rows = []
    for m in PTR_ROW_RE.finditer(text):
        asset_name = m.group(1).strip()
        ticker = m.group(2).strip().upper()
        tx_type_raw = m.group(3).strip().lower()
        tx_date_str = m.group(4)
        _notify_str = m.group(5)
        amount_min_str = m.group(6)
        amount_max_str = m.group(7)

        transaction_type = TYPE_MAP.get(m.group(3).strip().upper())
        if not transaction_type:
            continue

        tx_date = parse_date(tx_date_str)
        if not tx_date:
            continue

        amount_min, amount_max = parse_amount_range(amount_min_str, amount_max_str)

        rows.append({
            "asset_name": asset_name,
            "ticker": ticker,
            "transaction_type": transaction_type,
            "transaction_date": tx_date,
            "amount_min": amount_min,
            "amount_max": amount_max,
        })

    return rows


class HouseDisclosureSource:
    """Scrape House PTR filings from disclosures-clerk.house.gov."""

    def __init__(
        self,
        rate_limit_seconds: float = 0.6,
        user_agent: str = "DisclosureTrack/1.0 (transparency@disclosuretrack.local)",
    ):
        self.rate_limit_seconds = rate_limit_seconds
        self.user_agent = user_agent
        self._last_request = 0.0

    def _throttle(self) -> None:
        elapsed = time.time() - self._last_request
        if elapsed < self.rate_limit_seconds:
            time.sleep(self.rate_limit_seconds - elapsed)
        self._last_request = time.time()

    def _fetch_url(self, url: str) -> bytes:
        self._throttle()
        headers = {"User-Agent": self.user_agent}
        with httpx.Client(timeout=60.0, headers=headers, follow_redirects=True) as client:
            resp = client.get(url)
            resp.raise_for_status()
            return resp.content

    def _fetch_xml_index(self, year: int) -> ET.Element:
        """Download and parse the annual FD.xml index."""
        url = HOUSE_FD_URL.format(year=year)
        logger.info("Downloading House FD index: %s", url)
        data = self._fetch_url(url)

        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            xml_name = f"{year}FD.xml"
            with zf.open(xml_name) as f:
                return ET.parse(f).getroot()

    def _get_ptr_filings(self, root: ET.Element, since: date | None = None) -> list[dict]:
        """Extract PTR filing metadata from XML root."""
        ptrs = []
        for member in root.findall("Member"):
            filing_type_el = member.find("FilingType")
            if filing_type_el is None or filing_type_el.text != "P":
                continue

            fields = {child.tag: child.text for child in member}
            filing_date = parse_date(fields.get("FilingDate"))
            if not filing_date:
                continue

            if since and filing_date < since:
                continue

            ptrs.append({
                "last_name": fields.get("Last", ""),
                "first_name": fields.get("First", ""),
                "state_dst": fields.get("StateDst", ""),
                "filing_date": filing_date,
                "doc_id": fields.get("DocID", ""),
                "year": int(fields.get("Year", "2026")),
            })

        ptrs.sort(key=lambda x: x["filing_date"], reverse=True)
        return ptrs

    def _parse_ptr_pdf(self, pdf_bytes: bytes) -> list[dict]:
        """Parse a PTR PDF and extract transactions using pymupdf."""
        try:
            import fitz  # pymupdf
        except ImportError:
            logger.error("pymupdf not installed — cannot parse PTR PDFs")
            return []

        rows = []
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        for page in doc:
            text = page.get_text()
            if text:
                rows.extend(_parse_ptr_pdf_text(text))
        doc.close()
        return rows

    def fetch_transactions(
        self,
        limit: int | None = None,
        lookback_days: int = 90,
        year: int | None = None,
    ) -> list[dict]:
        """
        Fetch recent House PTR transactions.

        Args:
            limit: Max number of filings to parse PDFs for.
            lookback_days: Only parse filings from the last N days.
            year: Year to fetch (defaults to current year).
        """
        if year is None:
            year = date.today().year

        since = date.today() - timedelta(days=lookback_days)

        try:
            root = self._fetch_xml_index(year)
        except Exception as e:
            logger.warning("Failed to fetch House FD index for %d: %s", year, e)
            return []

        ptrs = self._get_ptr_filings(root, since=since)
        if not ptrs:
            logger.info("No recent House PTR filings since %s", since)
            return []

        if limit:
            ptrs = ptrs[:limit]

        logger.info("Parsing %d House PTR PDFs (since %s)", len(ptrs), since)

        all_records = []
        for i, ptr in enumerate(ptrs):
            doc_id = ptr["doc_id"]
            pdf_url = HOUSE_PTR_PDF_URL.format(year=ptr["year"], doc_id=doc_id)

            try:
                pdf_bytes = self._fetch_url(pdf_url)
            except Exception as e:
                logger.warning("Failed to download PTR PDF %s: %s", doc_id, e)
                continue

            transactions = self._parse_ptr_pdf(pdf_bytes)
            if not transactions:
                logger.debug("No transactions extracted from PTR %s", doc_id)
                continue

            full_name = f"{ptr['first_name']} {ptr['last_name']}".strip()
            state_dst = ptr["state_dst"]
            state = state_dst[:2] if len(state_dst) >= 2 else None
            district = state_dst[2:] if len(state_dst) > 2 else None

            for tx in transactions:
                record = {
                    "individual_slug": slugify_name(full_name),
                    "full_name": full_name,
                    "person_type": "politician",
                    "title": "Representative",
                    "organization_name": "U.S. House of Representatives",
                    "state": state,
                    "party": None,
                    "ticker": tx["ticker"],
                    "company_name": tx["asset_name"],
                    "transaction_type": tx["transaction_type"],
                    "transaction_date": tx["transaction_date"],
                    "disclosure_date": ptr["filing_date"],
                    "amount_min": tx["amount_min"],
                    "amount_max": tx["amount_max"],
                    "estimated_value": (tx["amount_min"] + tx["amount_max"]) // 2,
                    "source_url": pdf_url,
                    "filing_external_id": f"house-{slugify_name(full_name)}-{tx['ticker']}-{tx['transaction_date']}-ptr-{doc_id}",
                    "filing_type": "PTR",
                    "source": "house_disclosure",
                    "raw_payload": {
                        "doc_id": doc_id,
                        "state_dst": state_dst,
                        "filing_date": str(ptr["filing_date"]),
                        "asset_name": tx["asset_name"],
                        "amount_min": tx["amount_min"],
                        "amount_max": tx["amount_max"],
                    },
                    "owner": None,
                }
                all_records.append(record)

            logger.info(
                "PTR %d/%d: %s — %d transactions",
                i + 1,
                len(ptrs),
                full_name,
                len(transactions),
            )

        logger.info(
            "House disclosure: parsed %d filings, extracted %d records",
            len(ptrs),
            len(all_records),
        )
        return all_records
