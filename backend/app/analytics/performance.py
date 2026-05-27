from datetime import date, timedelta
from decimal import Decimal

WINDOWS = (7, 30, 90, 180, 365)


def _price_on_or_after(prices: dict[date, Decimal], target: date) -> Decimal | None:
    for offset in range(10):
        d = target + timedelta(days=offset)
        if d in prices:
            return prices[d]
    return None


def compute_trade_returns(
    transaction_type: str,
    transaction_date: date,
    prices: dict[date, Decimal],
) -> dict[str, Decimal | None]:
    """
    ROI after disclosure for buy/sell. For sells, positive return means stock fell (good timing).
    """
    base = _price_on_or_after(prices, transaction_date)
    if base is None or base == 0:
        return {f"return_{w}d": None for w in WINDOWS}

    results: dict[str, Decimal | None] = {}
    for window in WINDOWS:
        end_date = transaction_date + timedelta(days=window)
        end_price = _price_on_or_after(prices, end_date)
        if end_price is None:
            results[f"return_{window}d"] = None
            continue
        raw_return = (end_price - base) / base
        if transaction_type in ("sell", "partial_sale"):
            raw_return = -raw_return
        results[f"return_{window}d"] = round(raw_return * 100, 4)
    return results


def is_winning_trade(return_30d: Decimal | None, threshold: Decimal = Decimal("0")) -> bool | None:
    if return_30d is None:
        return None
    return return_30d > threshold
