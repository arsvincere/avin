# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.core.math import FLOAT_TOLERANCE, avg, is_zero, round_sig, wavg


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0.0, True),
        (-0.0, True),
        (FLOAT_TOLERANCE, True),
        (-FLOAT_TOLERANCE, True),
        (FLOAT_TOLERANCE / 2, True),
        (FLOAT_TOLERANCE * 2, False),
        (-FLOAT_TOLERANCE * 2, False),
        (1.0, False),
        (-1.0, False),
    ],
)
def test_is_zero(value: float, expected: bool) -> None:
    assert is_zero(value) is expected


@pytest.mark.parametrize(
    ("value", "sig", "expected"),
    [
        (0.0, 3, 0.0),
        (-0.0, 3, 0.0),
        (1234.56, 3, 1230.0),
        (1235.56, 3, 1240.0),
        (0.0012345, 3, 0.00123),
        (-0.04567, 2, -0.046),
        (9.8765, 4, 9.877),
    ],
)
def test_round_sig(value: float, sig: int, expected: float) -> None:
    assert round_sig(value, sig) == expected


def test_avg() -> None:
    assert avg([1.0, 2.0, 3.0]) == 2.0
    assert avg(x for x in [10.0, 20.0]) == 15.0
    assert avg([-5.0, 5.0]) == 0.0
    assert avg([42.0]) == 42.0


def test_avg_empty() -> None:
    with pytest.raises(ValueError, match="empty sequence"):
        avg([])

    with pytest.raises(ValueError, match="empty sequence"):
        avg(iter([]))


def test_wavg() -> None:
    assert wavg([10.0, 20.0], [1.0, 3.0]) == 17.5
    assert wavg([10.0, 20.0, 30.0], [1.0, 0.0, 3.0]) == 25.0
    assert wavg([10.0, 20.0], [1.0, FLOAT_TOLERANCE / 2]) == 10.0
    assert wavg((x for x in [2.0, 4.0]), (w for w in [1.0, 1.0])) == 3.0


def test_wavg_zero_total_weight() -> None:
    with pytest.raises(ValueError, match="Total weight"):
        wavg([], [])

    with pytest.raises(ValueError, match="Total weight"):
        wavg([10.0, 20.0], [0.0, 0.0])

    with pytest.raises(ValueError, match="Total weight"):
        wavg([10.0, 20.0], [1.0, -1.0])


def test_wavg_length_mismatch() -> None:
    with pytest.raises(ValueError):
        wavg([10.0, 20.0], [1.0])
