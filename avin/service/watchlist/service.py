# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.watchlist import Watchlist
from avin.storage.watchlist import WatchlistStorage


class WatchlistService:
    def __init__(self, storage: WatchlistStorage) -> None:
        self._storage = storage

    def is_exist(self, name: str) -> bool:
        return self._storage.is_exist(name)

    def names(self) -> list[str]:
        return self._storage.names()

    def save(self, wl: Watchlist) -> None:
        raw = msgspec.json.encode([str(iid) for iid in wl.iids])
        formatted = msgspec.json.format(raw, indent=2)
        self._storage.save(wl.name, formatted)

    def load(self, name: str) -> Watchlist:
        raw = self._storage.load(name)
        items = msgspec.json.decode(raw, type=list[str])
        iids = [InstrumentId.parse(item) for item in items]

        return Watchlist(name, iids)

    def delete(self, name: str) -> None:
        self._storage.delete(name)
