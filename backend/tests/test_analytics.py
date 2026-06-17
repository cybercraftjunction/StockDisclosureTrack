from datetime import date
from decimal import Decimal

from app.analytics.lag import compute_disclosure_lag, transparency_score_from_lag
from app.analytics.performance import compute_trade_returns, is_winning_trade


def test_disclosure_lag():
    assert compute_disclosure_lag(date(2024, 1, 1), date(2024, 1, 15)) == 14


def test_transparency_score():
    assert transparency_score_from_lag(0) == 100.0
    assert transparency_score_from_lag(45) == 0.0


def test_performance_returns():
    prices = {
        date(2024, 1, 1): Decimal("100"),
        date(2024, 1, 8): Decimal("110"),
        date(2024, 1, 31): Decimal("120"),
    }
    r = compute_trade_returns("buy", date(2024, 1, 1), prices)
    assert r["return_7d"] is not None
    assert is_winning_trade(r["return_30d"]) is True
