# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.chrono.day import Day
from avin.domain.chrono.time import Time
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.service.instruments.result import (
    InstrumentCacheResult,
    InstrumentDeleteResult,
    InstrumentInfoResult,
    InstrumentPruneResult,
)
from avin.service.port.service import PortService
from avin.storage.instruments import InstrumentsStorage
from avin.storage.instruments_key import InstrumentsKey
from avin.workspace.root import Workspace


class InstrumentsService:
    def __init__(
        self,
        wsp: Workspace,
        storage: InstrumentsStorage,
        port_service: PortService,
    ) -> None:
        self._wsp = wsp
        self._storage = storage
        self._port_svc = port_service
        self._cache: dict[  # TODO: use core LruCache?
            InstrumentsKey,
            dict[InstrumentId, InstrumentInfo],
        ] = {}

    async def cache(
        self, provider: Provider | None = None
    ) -> list[InstrumentCacheResult]:
        providers = (
            [provider]
            if provider is not None
            else list(self._wsp.data.providers)
        )
        results: list[InstrumentCacheResult] = []
        for provider in providers:
            results.append(await self._cache_provider(provider))

        return results

    def get_info(self, iid: InstrumentId) -> InstrumentInfo:
        key = InstrumentsKey(iid.provider, iid.exchange, iid.category)
        bucket = self._get_bucket(key)
        instrument = bucket.get(iid)
        if instrument is None:
            raise LookupError(f"Instrument '{iid}' not found")

        return instrument

    def get_list(
        self,
        provider: Provider,
        exchange: Exchange | None = None,
        category: Category | None = None,
    ) -> list[InstrumentInfo]:
        prefix = InstrumentsKey(provider, exchange, category)
        keys = [prefix] if prefix.is_file else self._storage.keys(prefix)

        result: list[InstrumentInfo] = []
        for key in keys:
            bucket = self._get_bucket(key)
            result.extend(bucket.values())

        if not result:
            raise FileNotFoundError(
                f"No cached instruments found for '{prefix}'"
            )

        return result

    def search(
        self,
        query: str = "",
        provider: Provider | None = None,
        exchange: Exchange | None = None,
        category: Category | None = None,
    ) -> list[InstrumentInfo]:
        keys = [
            key
            for key in self._storage.keys()
            if (provider is None or key.provider is provider)
            and (exchange is None or key.exchange is exchange)
            and (category is None or key.category is category)
        ]

        query = query.strip().lower()
        if not query:
            result: list[InstrumentInfo] = []
            for key in keys:
                bucket = self._get_bucket(key)
                result.extend(bucket.values())
            return result

        by_id: list[InstrumentInfo] = []
        by_name: list[InstrumentInfo] = []
        for key in keys:
            instruments = self._get_bucket(key).values()
            for i in instruments:
                if query in str(i.iid).lower():
                    by_id.append(i)
                elif query in i.name.lower():
                    by_name.append(i)

        return [*by_id, *by_name]

    def is_fresh(self, provider: Provider) -> bool:
        cached_at = self._storage.mtime(InstrumentsKey(provider))
        if cached_at is None:
            return False

        return Day.from_time(cached_at) == Day.from_time(Time.now())

    def info(self) -> InstrumentInfoResult:
        items = tuple(
            (key, len(self._get_bucket(key)), self._storage.size(key))
            for key in self._storage.keys()
        )

        return InstrumentInfoResult(items)

    def prune(self) -> InstrumentPruneResult:
        allowed = set(self._wsp.data.providers)
        cached = {
            key.provider
            for key in self._storage.keys()
            if key.provider is not None
        }
        remove = [p for p in Provider if p in cached and p not in allowed]

        for provider in remove:
            self._storage.delete(InstrumentsKey(provider))
            self._evict_provider(provider)

        return InstrumentPruneResult(tuple(remove))

    def delete(
        self,
        provider: Provider | None = None,
    ) -> InstrumentDeleteResult:
        key = InstrumentsKey(provider)
        existed = self._storage.is_exist(key)
        if existed:
            self._storage.delete(key)

        if provider is None:
            self._cache.clear()
        else:
            self._evict_provider(provider)

        return InstrumentDeleteResult(key, existed)

    def save_instruments(
        self,
        provider: Provider,
        infos: list[InstrumentInfo],
    ) -> None:
        self._save_instruments(provider, infos)

    async def _cache_provider(
        self, provider: Provider
    ) -> InstrumentCacheResult:
        port = self._port_svc.history_port(provider)
        await port.connect()
        try:
            instruments = await port.fetch_instruments()
        finally:
            await port.disconnect()

        packs = self._save_instruments(provider, instruments)

        return InstrumentCacheResult(provider, tuple(packs))

    def _save_instruments(
        self,
        provider: Provider,
        infos: list[InstrumentInfo],
    ) -> list[InstrumentPack]:
        packs = InstrumentPack.from_instruments(infos)
        self._evict_provider(provider)

        for pack in packs:
            key = InstrumentsKey(pack.provider, pack.exchange, pack.category)
            raw = msgspec.json.encode(pack.instruments)
            self._storage.save(key, raw)
            self._cache[key] = {info.iid: info for info in pack}

        return packs

    def _get_bucket(
        self, key: InstrumentsKey
    ) -> dict[InstrumentId, InstrumentInfo]:
        bucket = self._cache.get(key)
        if bucket is None:
            raw = self._storage.load(key)
            instruments = msgspec.json.decode(raw, type=list[InstrumentInfo])
            bucket = {info.iid: info for info in instruments}
            self._cache[key] = bucket

        return bucket

    def _evict_provider(self, provider: Provider) -> None:
        stale = [key for key in self._cache if key.provider is provider]
        for key in stale:
            del self._cache[key]
