# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.instrument.category import Category


def test_all_members_covered_in_str_test() -> None:
    assert len(Category) == 9


@pytest.mark.parametrize(
    ("member", "expected_str"),
    [
        (Category.INDEX, "Index"),
        (Category.SHARE, "Share"),
        (Category.FUTURE, "Future"),
        (Category.BOND, "Bond"),
        (Category.OPTION, "Option"),
        (Category.ETF, "ETF"),
        (Category.CURRENCY, "Currency"),
        (Category.SPOT, "Spot"),
        (Category.PERPETUAL, "Perpetual"),
    ],
)
def test_str_representation(member: Category, expected_str: str) -> None:
    assert str(member) == expected_str


@pytest.mark.parametrize("member", list(Category))
def test_key(member: Category) -> None:
    assert member.key() == member.name.lower()


@pytest.mark.parametrize("member", list(Category))
def test_roundtrip_key(member: Category) -> None:
    assert Category.from_key(member.key()) is member


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("share", Category.SHARE),
        ("SHARE", Category.SHARE),
        ("ShArE", Category.SHARE),
        ("  perpetual\n\t ", Category.PERPETUAL),
        ("etf", Category.ETF),
        ("ETF", Category.ETF),
        (" sPoT ", Category.SPOT),
    ],
)
def test_from_key_valid(raw: str, expected: Category) -> None:
    assert Category.from_key(raw) is expected


@pytest.mark.parametrize(
    "invalid_key", ["", "   ", "spotttt", "linear", "stock", "unknown"]
)
def test_from_key_unknown_raises_value_error(invalid_key: str) -> None:
    with pytest.raises(ValueError, match=f"Unknown category '{invalid_key}'"):
        Category.from_key(invalid_key)
