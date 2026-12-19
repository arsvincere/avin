# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.indicator.waves.trend_kind import TrendKind


def test_trend_kind_str_and_symbol() -> None:
    assert str(TrendKind.BULL) == "Bull"
    assert str(TrendKind.BEAR) == "Bear"
    assert TrendKind.BULL.symbol == "⬈"
    assert TrendKind.BEAR.symbol == "⬊"
