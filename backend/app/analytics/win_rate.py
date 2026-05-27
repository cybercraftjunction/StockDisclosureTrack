from decimal import Decimal
from statistics import mean, pstdev


def win_rate(returns: list[Decimal | float | None]) -> float | None:
    valid = [float(r) for r in returns if r is not None]
    if not valid:
        return None
    wins = sum(1 for r in valid if r > 0)
    return round(wins / len(valid) * 100, 2)


def sharpe_like_ratio(returns: list[float], risk_free: float = 0.0) -> float | None:
    """Simplified risk-adjusted metric (not annualized)."""
    if len(returns) < 2:
        return None
    excess = [r - risk_free for r in returns]
    std = pstdev(excess)
    if std == 0:
        return None
    return round(mean(excess) / std, 4)
