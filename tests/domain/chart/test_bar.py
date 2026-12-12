# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.chart.bar import Bar
from avin.domain.chart.bar_kind import BarKind
from avin.domain.market.price import Price
from avin.domain.market.price_range import PriceRange
from avin.domain.time.time import Time
from tests._factories.market import make_bar
from tests._factories.time import make_time


def test_creation_str_and_properties() -> None:
    t = make_time("2026-01-01 10:00")
    bar = Bar(t=t, o=100.0, h=110.0, l=95.0, c=105.0, v=1500.5)

    assert bar.t == t
    assert bar.dt == t.dt()
    assert bar.o == 100.0
    assert bar.h == 110.0
    assert bar.l == 95.0
    assert bar.c == 105.0
    assert bar.v == 1500.5
    assert str(bar) == "Bar 2026-01-01 10:00 100.0 110.0 95.0 105.0 1500.5"


def test_bull_bar_ranges_and_kind() -> None:
    bar = make_bar("2026-01-01 10:00", o=100.0, h=115.0, l=90.0, c=110.0)

    assert bar.kind is BarKind.BULL
    assert bar.is_bull() is True
    assert bar.is_bear() is False
    assert bar.is_neutral() is False

    assert bar.range() == PriceRange(Price(90.0), Price(115.0))
    assert bar.body() == PriceRange(Price(100.0), Price(110.0))
    assert bar.lower() == PriceRange(Price(90.0), Price(100.0))
    assert bar.upper() == PriceRange(Price(110.0), Price(115.0))


def test_bear_bar_ranges_and_kind() -> None:
    bar = make_bar("2026-01-01 10:00", o=110.0, h=115.0, l=90.0, c=100.0)

    assert bar.kind is BarKind.BEAR
    assert bar.is_bull() is False
    assert bar.is_bear() is True
    assert bar.is_neutral() is False

    assert bar.range() == PriceRange(Price(90.0), Price(115.0))
    assert bar.body() == PriceRange(Price(100.0), Price(110.0))
    assert bar.lower() == PriceRange(Price(90.0), Price(100.0))
    assert bar.upper() == PriceRange(Price(110.0), Price(115.0))


def test_neutral_doji_bar() -> None:
    bar = make_bar(
        "2026-01-01 10:00", o=100.0, h=105.0, l=95.0, c=100.0, v=0.0
    )

    assert bar.kind is BarKind.NEUTRAL
    assert bar.is_bull() is False
    assert bar.is_bear() is False
    assert bar.is_neutral() is True

    assert bar.range() == PriceRange(Price(95.0), Price(105.0))
    assert bar.body() == PriceRange(Price(100.0), Price(100.0))
    assert bar.lower() == PriceRange(Price(95.0), Price(100.0))
    assert bar.upper() == PriceRange(Price(100.0), Price(105.0))


def test_contains_price() -> None:
    bar = make_bar(Time(0), o=100.0, h=110.0, l=90.0, c=105.0)

    assert (89.99 in bar) is False
    assert (90.0 in bar) is True
    assert (102.5 in bar) is True
    assert (110.0 in bar) is True
    assert (110.01 in bar) is False


def test_join_bars() -> None:
    b1 = make_bar(
        "2026-01-01 10:00", o=100.0, h=108.0, l=98.0, c=105.0, v=200.0
    )
    b2 = make_bar(
        "2026-01-01 10:05", o=105.0, h=112.0, l=95.0, c=102.0, v=350.0
    )

    joined = Bar.join(b1, b2)

    assert joined == Bar(
        t=make_time("2026-01-01 10:00"),
        o=100.0,
        h=112.0,
        l=95.0,
        c=102.0,
        v=550.0,
    )


def test_join_reverse_order_raises_value_error() -> None:
    b1 = make_bar("2026-01-01 10:00", o=100.0, h=105.0, l=95.0, c=102.0)
    b2 = make_bar("2026-01-01 10:05", o=102.0, h=106.0, l=98.0, c=104.0)

    with pytest.raises(ValueError, match="Cannot join bars in reverse order"):
        Bar.join(b2, b1)


def test_immutability() -> None:
    bar = make_bar(Time(0))
    with pytest.raises(AttributeError):
        bar.c = 108.0  # type: ignore[misc]
