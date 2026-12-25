# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.command.asset import LoadAsset, LoadWatchlist
from tests._factories.instrument import make_symbol


def test_instrument_commands_creation_and_validation() -> None:
    symbol = make_symbol()
    sel_wl = LoadWatchlist(name="crypto")
    sel_asset = LoadAsset(symbol=symbol)

    assert sel_wl.name == "crypto"
    assert sel_asset.symbol == symbol

    with pytest.raises(ValueError, match="Watchlist name cannot be empty"):
        LoadWatchlist(name="   ")

    with pytest.raises(AttributeError):
        sel_wl.name = "other"  # type: ignore[misc]
