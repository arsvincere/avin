# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.asset.perpetual import Perpetual
from avin.domain.event.instrument import AssetChanged, WatchlistChanged
from tests._factories.instrument import make_perp_info, make_watchlist


def test_instrument_events_creation_and_immutability() -> None:
    wl = make_watchlist()
    asset = Perpetual(make_perp_info())

    ev_wl = WatchlistChanged(watchlist=wl)
    ev_asset = AssetChanged(asset=asset)

    assert ev_wl.watchlist is wl
    assert ev_asset.asset is asset

    with pytest.raises(AttributeError):
        ev_wl.watchlist = wl  # type: ignore[misc]
