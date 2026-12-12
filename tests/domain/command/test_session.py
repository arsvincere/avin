# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.command.session import SelectVenue
from avin.domain.market.venue import Venue


def test_session_commands_creation_and_immutability() -> None:
    cmd = SelectVenue(venue=Venue.BYBIT)
    assert cmd.venue is Venue.BYBIT

    with pytest.raises(AttributeError):
        cmd.venue = Venue.TBANK  # type: ignore[misc]
