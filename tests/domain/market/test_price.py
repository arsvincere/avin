# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.core.math import FLOAT_TOLERANCE
from avin.domain.market.price import Price


def test_creation_and_str() -> None:
    p = Price(123.45)
    assert p.value == 123.45
    assert isinstance(p.value, float)
    assert str(p) == "123.45"


def test_int_converted_to_float() -> None:
    p = Price(100)
    assert p.value == 100.0
    assert isinstance(p.value, float)
    assert str(p) == "100.0"


def test_is_zero() -> None:
    assert Price(0.0).is_zero is True
    assert Price(FLOAT_TOLERANCE / 2).is_zero is True
    assert Price(-FLOAT_TOLERANCE / 2).is_zero is True
    assert Price(10.0).is_zero is False


@pytest.mark.parametrize(
    ("raw", "expected_str"),
    [
        (0.00000001, "0.00000001"),
        (1e-10, "0.0000000001"),
        (0.1, "0.1"),
        (1.12543, "1.12543"),
        (-15.5, "-15.5"),
        (0.0, "0.0"),
    ],
)
def test_str_avoids_scientific_notation(
    raw: float, expected_str: str
) -> None:
    p = Price(raw)
    assert str(p) == expected_str


def test_ordering_and_equality() -> None:
    p1 = Price(10.5)
    p2 = Price(10.50)
    p3 = Price(20.0)

    assert p1 == p2
    assert p1 < p3
    assert p1 <= p2 <= p3
    assert p3 > p1
    assert len({p1, p2, p3}) == 2


@pytest.mark.parametrize(
    "non_finite",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_init_non_finite_raises_value_error(non_finite: float) -> None:
    with pytest.raises(ValueError, match="Price must be finite"):
        Price(non_finite)
