# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.indicator.waves.extremum_kind import ExtremumKind


def test_extremum_kind_str_and_symbol() -> None:
    assert str(ExtremumKind.MAX) == "Max"
    assert str(ExtremumKind.MIN) == "Min"
    assert ExtremumKind.MAX.symbol == ""
    assert ExtremumKind.MIN.symbol == ""
