"""Trade matching engine for canonicalization.

Workflow:
1. candidate_fingerprint → candidate group
2. Similarity scoring (source-independent signals)
3. Confidence classification
4. Canonical assignment
"""

import hashlib
import json
import re
from datetime import date
from enum import Enum

from sqlalchemy.orm import Session

from app.models.entities import Trade, SourceAuthority


class MatchConfidence(Enum):
    EXACT_MATCH = "exact_match"
    PROBABLE_MATCH = "probable_match"
    AMBIGUOUS_MATCH = "ambiguous_match"
    NON_MATCH = "non_match"


class AmountRelationship(Enum):
    """Relationship between two amount ranges."""
    EXACT = "exact"
    OVERLAP = "overlap"
    CONTAINED = "contained"
    DISJOINT = "disjoint"
    UNKNOWN = "unknown"


def make_candidate_fingerprint(
    individual_slug: str,
    ticker: str,
    tx_date: date,
    tx_type: str,
    amount_min: int | None,
) -> str:
    """Cross-source candidate grouping key.

    NOT a canonical identity — used for initial candidate grouping only.
    Same disclosure from any source produces the same fingerprint.
    """
    raw = f"{individual_slug}:{ticker}:{tx_date}:{tx_type}:{amount_min}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def make_relaxed_fingerprint(
    individual_slug: str,
    ticker: str,
    tx_date: date,
    tx_type: str,
) -> str:
    """Cross-source candidate grouping key (relaxed, excludes amount_min).

    Used for secondary matching pass to discover cross-source duplicates
    where sources disagree on amount ranges.
    """
    raw = f"{individual_slug}:{ticker}:{tx_date}:{tx_type}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def normalize_asset_name(name: str | None) -> str:
    """Normalize asset name for comparison.

    Uses word-boundary matching to avoid bugs like "corporation" → "oration".
    """
    if not name:
        return ""
    name = name.lower().strip()
    # Remove common prefixes
    for prefix in ["?", "common stock", "class a", "class b", "class c", "etf"]:
        name = name.replace(prefix, "")
    # Remove suffixes using word boundaries
    for suffix in ["inc.", "inc", "corp.", "corp", "corporation", "llc", "ltd.", "ltd", "co.", "co", "company"]:
        name = re.sub(r'\b' + re.escape(suffix) + r'\b', '', name)
    return name.strip()


def politician_identity_match(trade_a: Trade, trade_b: Trade) -> float:
    """Compare politician identities using canonical individual_id.

    Returns:
        1.0 if same individual_id
        0.5 if same politician_slug but different individual_id (fallback)
        0.0 if different politician entirely
    """
    # Primary: compare canonical individual_id
    if trade_a.individual_id and trade_b.individual_id:
        return 1.0 if trade_a.individual_id == trade_b.individual_id else 0.0

    # Fallback: compare politician_slug
    if trade_a.politician_slug and trade_b.politician_slug:
        return 1.0 if trade_a.politician_slug == trade_b.politician_slug else 0.0

    return 0.0


def amount_relationship(trade_a: Trade, trade_b: Trade) -> AmountRelationship:
    """Determine relationship between two amount ranges.

    Handles different bucket systems between CapitolTrades and CapitolExposed.
    """
    a_min = float(trade_a.amount_min or 0)
    a_max = float(trade_a.amount_max or 0)
    b_min = float(trade_b.amount_min or 0)
    b_max = float(trade_b.amount_max or 0)

    # Unknown ranges
    if (a_min == 0 and a_max == 0) or (b_min == 0 and b_max == 0):
        return AmountRelationship.UNKNOWN

    # Exact match
    if a_min == b_min and a_max == b_max:
        return AmountRelationship.EXACT

    # Check if one is contained within the other
    if a_min <= b_min and a_max >= b_max:
        return AmountRelationship.CONTAINED
    if b_min <= a_min and b_max >= a_max:
        return AmountRelationship.CONTAINED

    # Check overlap
    if a_min <= b_max and b_min <= a_max:
        return AmountRelationship.OVERLAP

    return AmountRelationship.DISJOINT


def amount_relationship_score(trade_a: Trade, trade_b: Trade) -> float:
    """Score amount relationship for matching.

    Returns:
        1.0 if EXACT or CONTAINED
        0.75 if OVERLAP
        0.25 if UNKNOWN (neutral, don't penalize)
        0.0 if DISJOINT
    """
    relationship = amount_relationship(trade_a, trade_b)

    scoring = {
        AmountRelationship.EXACT: 1.0,
        AmountRelationship.CONTAINED: 1.0,
        AmountRelationship.OVERLAP: 0.75,
        AmountRelationship.UNKNOWN: 0.25,
        AmountRelationship.DISJOINT: 0.0,
    }

    return scoring[relationship]


def source_url_match(trade_a: Trade, trade_b: Trade) -> float:
    """Compare normalized source URLs.

    Extracts disclosure PDF identifier from URL and compares.
    Returns:
        1.0 if same PDF
        0.0 if different PDF
        0.5 if either URL is missing
    """
    url_a = trade_a.source_url or ""
    url_b = trade_b.source_url or ""

    if not url_a or not url_b:
        return 0.5

    # Extract PDF filename (e.g., "20030387.pdf")
    pdf_pattern = re.compile(r'(\d{8})\.pdf', re.IGNORECASE)
    pdf_a = pdf_pattern.search(url_a)
    pdf_b = pdf_pattern.search(url_b)

    if pdf_a and pdf_b:
        return 1.0 if pdf_a.group(1) == pdf_b.group(1) else 0.0

    # Fallback: compare normalized URLs
    normalize = lambda u: re.sub(r'[^a-z0-9]', '', u.lower())
    return 1.0 if normalize(url_a) == normalize(url_b) else 0.0


def owner_match(trade_a: Trade, trade_b: Trade) -> float:
    """Compare owner fields.

    Returns:
        1.0 if same owner
        0.0 if different owner
        0.5 if either owner is unknown
    """
    owner_a = None
    owner_b = None

    if trade_a.filing and trade_a.filing.raw_payload:
        try:
            raw = json.loads(trade_a.filing.raw_payload) if isinstance(trade_a.filing.raw_payload, str) else trade_a.filing.raw_payload
            owner_a = raw.get("owner")
        except (json.JSONDecodeError, AttributeError):
            pass

    if trade_b.filing and trade_b.filing.raw_payload:
        try:
            raw = json.loads(trade_b.filing.raw_payload) if isinstance(trade_b.filing.raw_payload, str) else trade_b.filing.raw_payload
            owner_b = raw.get("owner")
        except (json.JSONDecodeError, AttributeError):
            pass

    if not owner_a or not owner_b:
        return 0.5

    return 1.0 if owner_a == owner_b else 0.0


def disclosure_lag_proximity(trade_a: Trade, trade_b: Trade) -> float:
    """Compare disclosure dates for proximity.

    Returns:
        1.0 if disclosure dates match
        0.5 if within 7 days
        0.0 if more than 7 days apart
    """
    if not trade_a.disclosure_date or not trade_b.disclosure_date:
        return 0.5

    lag = abs((trade_a.disclosure_date - trade_b.disclosure_date).days)

    if lag == 0:
        return 1.0
    elif lag <= 7:
        return 0.5
    else:
        return 0.0


def score_match(trade_a: Trade, trade_b: Trade) -> tuple[float, MatchConfidence]:
    """Score similarity using source-independent and supporting signals.

    Primary signals (source-independent):
    - politician_identity_match: +1.0
    - asset_name match: +1.0
    - disclosure_date match: +1.0
    - amount_relationship_score: +1.0

    Supporting signals (secondary):
    - source_url_match: +0.25
    - owner_match: +0.5
    - disclosure_lag_proximity: +0.5
    - source_hash match: +0.5

    Maximum possible score: 5.75
    """
    score = 0.0

    # Primary signals (source-independent)
    score += politician_identity_match(trade_a, trade_b) * 1.0
    if normalize_asset_name(trade_a.asset_name) == normalize_asset_name(trade_b.asset_name):
        score += 1.0
    if trade_a.disclosure_date == trade_b.disclosure_date:
        score += 1.0

    # Amount relationship signal
    score += amount_relationship_score(trade_a, trade_b) * 1.0

    # Supporting signals (secondary, reduced weight)
    score += source_url_match(trade_a, trade_b) * 0.25
    score += owner_match(trade_a, trade_b) * 0.5
    score += disclosure_lag_proximity(trade_a, trade_b) * 0.5

    # Source-specific signal (existing, half weight)
    if trade_a.source_hash and trade_a.source_hash == trade_b.source_hash:
        score += 0.5

    # Classification (updated thresholds)
    if score >= 4.5:
        return score, MatchConfidence.EXACT_MATCH
    elif score >= 3.5:
        return score, MatchConfidence.PROBABLE_MATCH
    elif score >= 2.5:
        return score, MatchConfidence.AMBIGUOUS_MATCH
    else:
        return score, MatchConfidence.NON_MATCH


def load_authority_map(db: Session) -> dict[str, int]:
    """Load source authority rankings from config table."""
    rows = db.query(SourceAuthority).filter(SourceAuthority.is_active == True).all()
    return {r.source_system: r.authority_rank for r in rows}


def select_canonical_representative(
    trades: list[Trade],
    authority_map: dict[str, int],
) -> Trade:
    """Select the trade from the highest-authority source as canonical representative."""
    return max(trades, key=lambda t: authority_map.get(t.source_system or "", 0))


def find_cross_source_candidates(db: Session) -> list[dict]:
    """Find cross-source candidate groups using relaxed fingerprint.

    Returns list of candidate groups with trades from different sources.
    """
    from sqlalchemy import func

    # Find relaxed fingerprint groups with multiple sources
    results = db.query(
        Trade.politician_slug,
        Trade.individual_id,
        Trade.asset_id,
        Trade.transaction_date,
        Trade.transaction_type,
        func.group_concat(func.distinct(Trade.source_system)).label('sources'),
        func.count(Trade.id).label('trade_count'),
    ).group_by(
        Trade.politician_slug,
        Trade.individual_id,
        Trade.asset_id,
        Trade.transaction_date,
        Trade.transaction_type,
    ).having(
        func.count(func.distinct(Trade.source_system)) > 1
    ).all()

    candidates = []
    for row in results:
        # Get all trades in this group
        trades = db.query(Trade).filter(
            Trade.politician_slug == row.politician_slug,
            Trade.individual_id == row.individual_id,
            Trade.asset_id == row.asset_id,
            Trade.transaction_date == row.transaction_date,
            Trade.transaction_type == row.transaction_type,
        ).all()

        # Only include groups with trades from different sources
        sources = set(t.source_system for t in trades)
        if len(sources) > 1:
            candidates.append({
                'trades': trades,
                'sources': list(sources),
                'relaxed_fp': make_relaxed_fingerprint(
                    row.politician_slug,
                    trades[0].asset.ticker if trades[0].asset else '',
                    row.transaction_date,
                    row.transaction_type,
                ),
            })

    return candidates


def classify_relaxed_match(
    trade_a: Trade,
    trade_b: Trade,
    authority_map: dict[str, int],
) -> dict:
    """Classify a relaxed-fingerprint match using enhanced scoring.

    Returns dict with score, classification, and signal breakdown.
    """
    score, classification = score_match(trade_a, trade_b)

    # Build signal breakdown for auditability
    breakdown = {
        'politician_identity_score': politician_identity_match(trade_a, trade_b),
        'asset_name_match': normalize_asset_name(trade_a.asset_name) == normalize_asset_name(trade_b.asset_name),
        'disclosure_date_match': trade_a.disclosure_date == trade_b.disclosure_date,
        'amount_relationship': amount_relationship(trade_a, trade_b).value,
        'amount_relationship_score': amount_relationship_score(trade_a, trade_b),
        'source_url_score': source_url_match(trade_a, trade_b),
        'owner_score': owner_match(trade_a, trade_b),
        'disclosure_lag_score': disclosure_lag_proximity(trade_a, trade_b),
        'source_hash_match': trade_a.source_hash == trade_b.source_hash if trade_a.source_hash and trade_b.source_hash else None,
        'authority_a': authority_map.get(trade_a.source_system or "", 0),
        'authority_b': authority_map.get(trade_b.source_system or "", 0),
    }

    return {
        'score': score,
        'classification': classification,
        'breakdown': breakdown,
    }
