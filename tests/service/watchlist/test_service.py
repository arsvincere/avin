# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.service.watchlist.service import WatchlistService
from avin.storage.watchlist import WatchlistStorage
from tests._factories.instrument import make_symbol, make_watchlist


def test_watchlist_service_crud(watchlist_storage: WatchlistStorage) -> None:
    svc = WatchlistService(watchlist_storage)

    assert svc.names() == []
    assert svc.is_exist("crypto") is False

    wl = make_watchlist(
        "crypto",
        [
            make_symbol("BYBIT.PERPETUAL.BTCUSDT"),
            make_symbol("BYBIT.SPOT.ETHUSDT"),
        ],
    )
    svc.save(wl)

    assert svc.is_exist("crypto") is True
    assert svc.names() == ["crypto"]

    loaded = svc.load("crypto")
    assert loaded.name == "crypto"
    assert loaded.symbols == wl.symbols

    svc.delete("crypto")
    assert svc.is_exist("crypto") is False
    assert svc.names() == []
