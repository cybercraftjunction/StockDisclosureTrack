from datetime import date
from decimal import Decimal

from app.analytics.lag import compute_disclosure_lag, transparency_score_from_lag
from app.analytics.performance import compute_trade_returns, is_winning_trade
from app.analytics.portfolio import concentration_score, diversification_score
from app.analytics.win_rate import sharpe_like_ratio, win_rate


def test_disclosure_lag():
    assert compute_disclosure_lag(date(2024, 1, 1), date(2024, 1, 15)) == 14


def test_transparency_score():
    assert transparency_score_from_lag(0) == 100.0
    assert transparency_score_from_lag(45) == 0.0


def test_win_rate():
    assert win_rate([10, -5, 3, None]) == 66.67


def test_concentration():
    assert concentration_score([50, 50]) == 0.5


def test_performance_returns():
    prices = {
        date(2024, 1, 1): Decimal("100"),
        date(2024, 1, 8): Decimal("110"),
        date(2024, 1, 31): Decimal("120"),
    }
    r = compute_trade_returns("buy", date(2024, 1, 1), prices)
    assert r["return_7d"] is not None
    assert is_winning_trade(r["return_30d"]) is True


def test_sharpe_like():
    assert sharpe_like_ratio([1, 2, 3, 4]) is not None
