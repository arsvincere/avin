# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Callable

from avin.core.lru_cache import LruCache
from avin.domain.asset.any import AnyAsset
from avin.domain.chart.chart import Chart
from avin.domain.data.provider import Provider
from avin.domain.instrument.symbol import Symbol
from avin.domain.time.timeframe import TimeFrame


class AssetState:
    def __init__(
        self,
        *,
        max_assets: int | None,
        on_evict: Callable[[Symbol, AnyAsset], None] | None = None,
        can_evict: Callable[[Symbol, AnyAsset], bool] | None = None,
    ) -> None:
        self._cache: LruCache[tuple[Provider, Symbol], AnyAsset] = LruCache(
            max_size=max_assets,
            on_evict=on_evict,
            can_evict=can_evict,
        )

    def __contains__(self, iid: Symbol) -> bool:
        return iid in self._cache

    def __len__(self) -> int:
        return len(self._cache)

    def get(self, provider: Provider, iid: Symbol) -> AnyAsset | None:
        return self._cache.get(iid)

    def require(self, iid: Symbol) -> AnyAsset:
        asset = self._cache.get(iid)
        if asset is None:
            raise LookupError(f"Asset '{iid}' not found in state")

        return asset

    def put(self, asset: AnyAsset) -> None:
        self._cache.put(asset.key(), asset)

    def list(self) -> tuple[AnyAsset, ...]:
        return self._cache.values()

    def chart(self, iid: Symbol, tf: TimeFrame) -> Chart | None:
        asset = self._cache.get(iid)
        if asset is None or not asset.has_chart(tf):
            return None

        return asset.chart(tf)

    def clear(self) -> None:
        self._cache.clear()
