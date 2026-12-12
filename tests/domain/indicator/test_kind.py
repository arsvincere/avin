# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.indicator.kind import IndicatorKind


def test_all_members_and_values() -> None:
    assert len(IndicatorKind) == 2
    assert IndicatorKind.CHART == "Chart"
    assert IndicatorKind.ASSET == "Asset"
    assert str(IndicatorKind.CHART) == "Chart"
    assert str(IndicatorKind.ASSET) == "Asset"


@pytest.mark.parametrize("member", list(IndicatorKind))
def test_key_and_roundtrip(member: IndicatorKind) -> None:
    assert member.key() == member.name.lower()
    assert IndicatorKind.from_key(member.key()) is member


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("chart", IndicatorKind.CHART),
        ("CHART", IndicatorKind.CHART),
        ("  ChArT \n\t ", IndicatorKind.CHART),
        ("asset", IndicatorKind.ASSET),
        ("ASSET", IndicatorKind.ASSET),
        (" aSsEt ", IndicatorKind.ASSET),
    ],
)
def test_from_key_valid(raw: str, expected: IndicatorKind) -> None:
    assert IndicatorKind.from_key(raw) is expected


@pytest.mark.parametrize("invalid", ["", "   ", "indicator", "unknown"])
def test_from_key_unknown_raises_value_error(invalid: str) -> None:
    with pytest.raises(
        ValueError,
        match=f"Unknown indicator kind '{invalid}'. Available: CHART, ASSET",
    ):
        IndicatorKind.from_key(invalid)
