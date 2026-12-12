# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.service.watchlist.service import WatchlistService
from avin.storage.watchlist import WatchlistStorage
from tests._factories.instrument import make_iid, make_watchlist


def test_watchlist_service_crud(watchlist_storage: WatchlistStorage) -> None:
    svc = WatchlistService(watchlist_storage)

    assert svc.names() == []
    assert svc.is_exist("crypto") is False

    wl = make_watchlist(
        "crypto",
        [
            make_iid("BYBIT.PERPETUAL.BTCUSDT"),
            make_iid("BYBIT.SPOT.ETHUSDT"),
        ],
    )
    svc.save(wl)

    assert svc.is_exist("crypto") is True
    assert svc.names() == ["crypto"]

    loaded = svc.load("crypto")
    assert loaded.name == "crypto"
    assert loaded.iids == wl.iids

    svc.delete("crypto")
    assert svc.is_exist("crypto") is False
    assert svc.names() == []
