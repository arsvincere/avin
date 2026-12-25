# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.instrument.watchlist import Watchlist
from avin.domain.order.venue import Venue
from tests._factories.instrument import make_symbol


def test_watchlist_creation_and_collection_operations() -> None:
    btc = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    eth = make_symbol("BYBIT.PERPETUAL.ETHUSDT")
    sber = make_symbol("MOEX.SHARE.SBER")

    wl = Watchlist("  crypto  ", [btc, eth])

    assert wl.name == "crypto"
    assert str(wl) == "crypto"
    assert wl.symbols == [btc, eth]
    assert wl.is_empty is False
    assert len(wl) == 2
    assert wl[0] == btc
    assert wl[1] == eth
    assert list(wl) == [btc, eth]
    assert btc in wl
    assert sber not in wl

    wl.add(sber)
    assert wl.symbols == [btc, eth, sber]

    wl.remove(eth)
    assert wl.symbols == [btc, sber]

    wl.clear()
    assert len(wl) == 0
    assert wl.symbols == []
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
    assert wl.symbols == [
        make_symbol("BYBIT.PERPETUAL.BTCUSDT"),
        make_symbol("BYBIT.PERPETUAL.ETHUSDT"),
        make_symbol("BYBIT.PERPETUAL.SOLUSDT"),
        make_symbol("BYBIT.PERPETUAL.XRPUSDT"),
    ]


def test_watchlist_default_unsupported_venue_raises() -> None:
    with pytest.raises(NotImplementedError, match="Unknown venue"):
        Watchlist.default(Venue.TBANK)
