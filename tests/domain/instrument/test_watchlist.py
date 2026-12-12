# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.instrument.watchlist import Watchlist
from avin.domain.market.venue import Venue
from tests._factories.instrument import make_iid


def test_watchlist_creation_and_collection_operations() -> None:
    btc = make_iid("BYBIT.PERPETUAL.BTCUSDT")
    eth = make_iid("BYBIT.PERPETUAL.ETHUSDT")
    sber = make_iid("MOEX.SHARE.SBER")

    wl = Watchlist("  crypto  ", [btc, eth])

    assert wl.name == "crypto"
    assert str(wl) == "crypto"
    assert wl.iids == [btc, eth]
    assert wl.is_empty is False
    assert len(wl) == 2
    assert wl[0] == btc
    assert wl[1] == eth
    assert list(wl) == [btc, eth]
    assert btc in wl
    assert sber not in wl

    wl.add(sber)
    assert wl.iids == [btc, eth, sber]

    wl.remove(eth)
    assert wl.iids == [btc, sber]

    wl.clear()
    assert len(wl) == 0
    assert wl.iids == []
    assert wl.is_empty is True


@pytest.mark.parametrize(
    ("bad_name", "match"),
    [
        ("", "Watchlist name cannot be empty"),
        ("   \t\n ", "Watchlist name cannot be empty"),
        ("dir/crypto", "cannot contain path separators"),
        ("dir\\crypto", "cannot contain path separators"),
    ],
)
def test_watchlist_invalid_name_raises(bad_name: str, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        Watchlist(bad_name, [])


def test_watchlist_default_bybit() -> None:
    wl = Watchlist.default(Venue.BYBIT)

    assert wl.name == "default"
    assert wl.iids == [
        make_iid("BYBIT.PERPETUAL.BTCUSDT"),
        make_iid("BYBIT.PERPETUAL.ETHUSDT"),
        make_iid("BYBIT.PERPETUAL.SOLUSDT"),
        make_iid("BYBIT.PERPETUAL.XRPUSDT"),
    ]


def test_watchlist_default_unsupported_venue_raises() -> None:
    with pytest.raises(NotImplementedError, match="Unknown venue"):
        Watchlist.default(Venue.TBANK)
