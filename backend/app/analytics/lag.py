from datetime import date


def compute_disclosure_lag(transaction_date: date, disclosure_date: date) -> int:
    """Days between trade execution and public disclosure."""
    return max(0, (disclosure_date - transaction_date).days)


def transparency_score_from_lag(avg_lag_days: float, max_lag: float = 45.0) -> float:
    """
    Score 0-100: lower disclosure lag = higher transparency.
    Deterministic and testable.
    """
    if avg_lag_days <= 0:
        return 100.0
    score = 100.0 * (1.0 - min(avg_lag_days / max_lag, 1.0))
    return round(max(0.0, min(100.0, score)), 2)
