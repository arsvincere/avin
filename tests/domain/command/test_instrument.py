# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.command.instrument import LoadAsset, LoadWatchlist
from tests._factories.instrument import make_iid


def test_instrument_commands_creation_and_validation() -> None:
    iid = make_iid()
    sel_wl = LoadWatchlist(name="crypto")
    sel_asset = LoadAsset(iid=iid)

    assert sel_wl.name == "crypto"
    assert sel_asset.iid == iid

    with pytest.raises(ValueError, match="Watchlist name cannot be empty"):
        LoadWatchlist(name="   ")

    with pytest.raises(AttributeError):
        sel_wl.name = "other"  # type: ignore[misc]
