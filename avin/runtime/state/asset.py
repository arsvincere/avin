# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Callable, Iterable

from avin.core.cache import LruCache
from avin.domain.asset.any import AnyAsset
from avin.domain.chart.chart import Chart
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.instrument.instrument_id import InstrumentId


class AssetState:
    def __init__(
        self,
        *,
        max_assets: int | None,
        on_evict: Callable[[InstrumentId, AnyAsset], None] | None = None,
        can_evict: Callable[[InstrumentId, AnyAsset], bool] | None = None,
    ) -> None:
        self._cache: LruCache[InstrumentId, AnyAsset] = LruCache(
            max_size=max_assets,
            on_evict=on_evict,
            can_evict=can_evict,
        )

    def __contains__(self, iid: InstrumentId) -> bool:
        return iid in self._cache

    def __len__(self) -> int:
        return len(self._cache)

    def get(self, iid: InstrumentId) -> AnyAsset | None:
        return self._cache.get(iid)

    def put(self, asset: AnyAsset) -> None:
        self._cache.put(asset.iid, asset)

    def list(self) -> Iterable[AnyAsset]:
        return self._cache.values()

    def require(self, iid: InstrumentId) -> AnyAsset:
        asset = self._cache.get(iid)
        if asset is None:
            raise LookupError(f"Asset '{iid}' not found in state")

        return asset

    def chart(self, iid: InstrumentId, tf: TimeFrame) -> Chart | None:
        asset = self._cache.get(iid)
        if asset is None:
            return None

        return asset.chart(tf)

    def clear(self) -> None:
        self._cache.clear()
