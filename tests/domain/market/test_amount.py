# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import math

import msgspec
import pytest
from avin.core.math import FLOAT_TOLERANCE
from avin.domain.market.amount import Amount


def test_init_and_str() -> None:
    amount = Amount(125.5)
    assert amount.value == 125.5
    assert str(amount) == "125.5"

    negative = Amount(-0.05)
    assert negative.value == -0.05
    assert str(negative) == "-0.05"

    zero = Amount(0.0)
    assert str(zero) == "0.0"


def test_int_converted_to_float() -> None:
    amount = Amount(42)
    assert amount.value == 42.0
    assert isinstance(amount.value, float)


def test_is_zero() -> None:
    assert Amount(0.0).is_zero is True
    assert Amount(FLOAT_TOLERANCE / 2).is_zero is True
    assert Amount(-FLOAT_TOLERANCE / 2).is_zero is True
    assert Amount(1.0).is_zero is False
    assert Amount(-1.0).is_zero is False


def test_ordering_and_equality() -> None:
    a1 = Amount(10.0)
    a2 = Amount(10.0)
    a3 = Amount(20.5)

    assert a1 == a2
    assert a1 < a3
    assert a3 > a1
    assert hash(a1) == hash(a2)
    assert len({a1, a2, a3}) == 2


@pytest.mark.parametrize("invalid", [math.nan, math.inf, -math.inf])
def test_non_finite_raises_value_error(invalid: float) -> None:
    with pytest.raises(ValueError, match="Amount must be finite"):
        Amount(invalid)


def test_msgspec_roundtrip() -> None:
    original = Amount(42.75)
    encoded = msgspec.json.encode(original)
    decoded = msgspec.json.decode(encoded, type=Amount)
    assert decoded == original
