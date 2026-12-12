# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.provider import Provider


@pytest.mark.parametrize(
    ("member", "expected_str", "expected_key"),
    [
        (Provider.BYBIT, "Bybit", "bybit"),
        (Provider.TBANK, "T-Bank", "tbank"),
        (Provider.MOEXALGO, "MOEXALGO", "moexalgo"),
    ],
)
def test_str_and_key(
    member: Provider, expected_str: str, expected_key: str
) -> None:
    assert str(member) == expected_str
    assert member.key() == expected_key


def test_all_members_covered() -> None:
    assert len(Provider) == 3


@pytest.mark.parametrize("member", list(Provider))
def test_roundtrip_key(member: Provider) -> None:
    assert Provider.from_key(member.key()) is member


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("bybit", Provider.BYBIT),
        ("BYBIT", Provider.BYBIT),
        ("tbank", Provider.TBANK),
        ("  TBANK \n\t ", Provider.TBANK),
        ("moexalgo", Provider.MOEXALGO),
        ("MoExAlGo", Provider.MOEXALGO),
    ],
)
def test_from_key_valid(raw: str, expected: Provider) -> None:
    assert Provider.from_key(raw) is expected


@pytest.mark.parametrize(
    "invalid_key", ["", "   ", "t-bank", "moex_", "unknown"]
)
def test_from_key_unknown_raises_value_error(invalid_key: str) -> None:
    with pytest.raises(
        ValueError, match=f"Unknown DataProvider '{invalid_key}'"
    ):
        Provider.from_key(invalid_key)


def test_from_key_error_lists_available_members() -> None:
    with pytest.raises(ValueError, match="Available: BYBIT, TBANK, MOEXALGO"):
        Provider.from_key("invalid")
