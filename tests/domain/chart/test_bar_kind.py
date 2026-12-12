# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.chart.bar_kind import BarKind


@pytest.mark.parametrize(
    ("member", "expected_value", "expected_str"),
    [
        (BarKind.BEAR, -1, "Bear"),
        (BarKind.NEUTRAL, 0, "Neutral"),
        (BarKind.BULL, 1, "Bull"),
    ],
)
def test_values_and_str(
    member: BarKind, expected_value: int, expected_str: str
) -> None:
    assert member.value == expected_value
    assert str(member) == expected_str


def test_members_count() -> None:
    assert len(BarKind) == 3


def test_identity_and_equality() -> None:
    assert BarKind.BULL is BarKind(1)
    assert BarKind.NEUTRAL is BarKind(0)
    assert BarKind.BEAR is BarKind(-1)
    assert BarKind.BULL != BarKind.BEAR
