# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.chrono.day import Day
from avin.domain.chrono.year import Year
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.symbol import Symbol
from avin.service.data.converter.bar import BarConverter
from avin.service.data.converter.tick import TickConverter
from avin.service.data.downloader import DataDownloader
from avin.service.data.pruner.pruner import DataPruner
from avin.service.data.pruner.result import DataPruneResult
from avin.service.data.result import (
    DataConvertResult,
    DataDeleteResult,
    DataDownloadResult,
    DataInfoResult,
    DataUpdateItem,
    DataUpdateResult,
)
from avin.service.data.syncer.result import DataSyncResult
from avin.service.data.syncer.syncer import DataSyncer
from avin.service.data.updater import DataUpdater
from avin.service.port.service import PortService
from avin.service.watchlist.service import WatchlistService
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.workspace.root import Workspace


class DataService:
    def __init__(
        self,
        wsp: Workspace,
        storage: DataStorage,
        port_service: PortService,
        watchlist_service: WatchlistService,
    ) -> None:
        self._wsp = wsp
        self._storage = storage
        self._port_svc = port_service
        self._wl_svc = watchlist_service

    def info(
        self,
        provider: Provider | None = None,
        symbol: Symbol | None = None,
        md: MarketData | None = None,
    ) -> DataInfoResult:
        prefix = DataKey(provider, symbol, md)
        items = tuple(
            (key, self._storage.size(key))
            for key in self._storage.keys(prefix)
        )

        return DataInfoResult(items)

    async def download(
        self,
        provider: Provider,
        symbol: Symbol,
        md: MarketData,
        year: Year | None = None,
    ) -> DataDownloadResult:
        port = self._port_svc.history_port(provider)
        await port.connect()
        downloader = DataDownloader(self._storage, port)

        try:
            if md.is_bar:
                return await downloader.download_bar(symbol, md, year)
            if md.is_tick:
                return await downloader.download_tick_year(symbol, year)
            raise NotImplementedError(f"Downloading {md} not implemented")
        finally:
            await port.disconnect()

    def convert(
        self,
        provider: Provider,
        symbol: Symbol,
        source: MarketData,
        target: MarketData,
        year: Year | None = None,
    ) -> DataConvertResult:
        if not MarketData.can_convert(source, target):
            raise ValueError(f"Cannot convert {source} to {target}")

        if source.is_bar:
            c = BarConverter(self._storage)
            return c.convert_bar(provider, symbol, source, target, year)

        if source.is_tick:
            c = TickConverter(self._storage)
            return c.convert_tick(provider, symbol, target, year)

        raise NotImplementedError(f"Converting {source} not implemented")

    async def update(
        self,
        provider: Provider | None = None,
        symbol: Symbol | None = None,
        md: MarketData | None = None,
    ) -> DataUpdateResult:
        _ = DataKey(provider, symbol, md)  # check correctness
        if provider is not None:
            providers = [provider]
        else:
            providers = self._storage.available_providers()

        updated: list[DataUpdateItem] = []
        for provider in providers:
            prefix = DataKey(provider, symbol, md)
            port = self._port_svc.history_port(provider)
            await port.connect()
            try:
                updater = DataUpdater(self._storage, port)
                res = await updater.update(prefix)
                updated.extend(res.items)
            finally:
                await port.disconnect()

        return DataUpdateResult(tuple(updated))

    def delete(
        self,
        provider: Provider | None = None,
        symbol: Symbol | None = None,
        md: MarketData | None = None,
        year: Year | None = None,
        day: Day | None = None,
    ) -> DataDeleteResult:
        key = DataKey(provider, symbol, md, year, day)
        existed = self._storage.is_exist(key)
        if existed:
            self._storage.delete(key)

        return DataDeleteResult(key, existed)

    async def sync(
        self,
        force: bool = False,
        status: bool = False,
    ) -> DataSyncResult:
        syncer = DataSyncer(self._storage, self._port_svc, self._wl_svc)

        return await syncer.sync(self._wsp.data, force=force, status=status)

    def prune(self) -> DataPruneResult:
        pruner = DataPruner(self._storage, self._wl_svc)

        return pruner.prune(self._wsp.data)
