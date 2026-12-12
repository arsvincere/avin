# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.market.venue import Venue


def test_venue_members_str_and_key() -> None:
    assert len(Venue) == 2
    assert str(Venue.BYBIT) == "Bybit"
    assert str(Venue.TBANK) == "T-Bank"
    assert Venue.BYBIT.key() == "bybit"
    assert Venue.TBANK.key() == "tbank"


def test_venue_from_key() -> None:
    assert Venue.from_key("bybit") is Venue.BYBIT
    assert Venue.from_key("  TBANK  ") is Venue.TBANK
    assert Venue.from_key("Bybit") is Venue.BYBIT

    with pytest.raises(ValueError, match="Unknown venue"):
        Venue.from_key("unknown")
