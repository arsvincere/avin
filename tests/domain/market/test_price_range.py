# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
import pytest
from avin.domain.market.price import Price
from avin.domain.market.price_range import PriceRange


def test_creation_str_and_width() -> None:
    low = Price(100.5)
    high = Price(105.75)
    pr = PriceRange(low, high)

    assert pr.low == low
    assert pr.high == high
    assert str(pr) == "[100.5, 105.75]"
    assert pr.width() == pytest.approx(5.25)


def test_zero_width_range() -> None:
    p = Price(250.0)
    pr = PriceRange(p, p)

    assert pr.width() == 0.0
    assert str(pr) == "[250.0, 250.0]"
    assert (p in pr) is True


def test_contains_closed_boundaries() -> None:
    below = Price(99.99)
    low = Price(100.0)
    middle = Price(102.5)
    high = Price(105.0)
    above = Price(105.01)

    pr = PriceRange(low, high)

    assert (below in pr) is False
    assert (low in pr) is True
    assert (middle in pr) is True
    assert (high in pr) is True
    assert (above in pr) is False


def test_equality_and_msgspec_roundtrip() -> None:
    pr1 = PriceRange(Price(10.0), Price(20.0))
    pr2 = PriceRange(Price(10), Price(20))
    pr3 = PriceRange(Price(10.0), Price(25.0))

    assert pr1 == pr2
    assert pr1 != pr3

    encoded = msgspec.json.encode(pr1)
    decoded = msgspec.json.decode(encoded, type=PriceRange)
    assert decoded == pr1


def test_low_greater_than_high_raises_value_error() -> None:
    low = Price(110.0)
    high = Price(100.0)

    with pytest.raises(ValueError, match="PriceRange low > high"):
        PriceRange(low, high)
