# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.event.session import VenueChanged
from avin.domain.market.venue import Venue


def test_session_events_creation_and_immutability() -> None:
    ev = VenueChanged(venue=Venue.BYBIT)
    assert ev.venue is Venue.BYBIT

    with pytest.raises(AttributeError):
        ev.venue = Venue.TBANK  # type: ignore[misc]
