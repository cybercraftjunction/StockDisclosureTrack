from collections import defaultdict


def concentration_score(weights: list[float]) -> float:
    """Herfindahl-style concentration: sum of squared weights (0-1 scale)."""
    if not weights:
        return 0.0
    total = sum(weights)
    if total <= 0:
        return 0.0
    normalized = [w / total for w in weights]
    return round(sum(w * w for w in normalized), 4)


def diversification_score(weights: list[float]) -> float:
    """Inverse concentration mapped to 0-100."""
    hhi = concentration_score(weights)
    return round((1.0 - hhi) * 100, 2)


def sector_exposure(
    holdings: list[tuple[str, float]],
) -> list[dict[str, float | str | int]]:
    """
    holdings: list of (sector_name, weight_pct)
    """
    agg: dict[str, float] = defaultdict(float)
    counts: dict[str, int] = defaultdict(int)
    for sector, weight in holdings:
        agg[sector] += weight
        counts[sector] += 1
    total = sum(agg.values()) or 1.0
    return [
        {
            "sector": sector,
            "weight_pct": round(agg[sector] / total * 100, 2),
            "trade_count": counts[sector],
        }
        for sector in sorted(agg, key=lambda s: agg[s], reverse=True)
    ]
