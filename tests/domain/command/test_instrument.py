# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.command.instrument import SelectAsset, SelectWatchlist
from tests._factories.instrument import make_iid


def test_instrument_commands_creation_and_validation() -> None:
    iid = make_iid()
    sel_wl = SelectWatchlist(name="crypto")
    sel_asset = SelectAsset(iid=iid)

    assert sel_wl.name == "crypto"
    assert sel_asset.iid == iid

    with pytest.raises(ValueError, match="Watchlist name cannot be empty"):
        SelectWatchlist(name="   ")

    with pytest.raises(AttributeError):
        sel_wl.name = "other"  # type: ignore[misc]
