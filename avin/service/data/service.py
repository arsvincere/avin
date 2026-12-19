# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.day import Day
from avin.domain.time.year import Year
from avin.service.data.converter import DataConverter
from avin.service.data.downloader import DataDownloader
from avin.service.data.result import (
    DataConvertResult,
    DataDeleteResult,
    DataDownloadResult,
    DataInfoResult,
    DataPruneResult,
    DataUpdateItem,
    DataUpdateResult,
)
from avin.service.data.syncer.result import DataSyncResult
from avin.service.data.syncer.syncer import DataSyncer
from avin.service.data.updater import DataUpdater
from avin.service.gateway.service import GatewayService
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.workspace.root import Workspace


class DataService:
    def __init__(
        self,
        wsp: Workspace,
        storage: DataStorage,
        gateway_service: GatewayService,
    ) -> None:
        self._wsp = wsp
        self._storage = storage
        self._gate_svc = gateway_service

    def info(
        self,
        provider: Provider | None = None,
        iid: InstrumentId | None = None,
        md: MarketData | None = None,
    ) -> DataInfoResult:
        prefix = DataKey(provider, iid, md)
        items = tuple(
            (key, self._storage.size(key))
            for key in self._storage.keys(prefix)
        )

        return DataInfoResult(items)

    async def download(
        self,
        provider: Provider,
        iid: InstrumentId,
        md: MarketData,
        year: Year | None = None,
    ) -> DataDownloadResult:
        gate = self._gate_svc.history_gate(provider)
        await gate.connect()
        try:
            downloader = DataDownloader(self._storage, gate)
            return await downloader.download(iid, md, year)
        finally:
            await gate.disconnect()

    def convert(
        self,
        provider: Provider,
        iid: InstrumentId,
        source: MarketData,
        target: MarketData,
        year: Year | None = None,
    ) -> DataConvertResult:
        converter = DataConverter(self._storage)

        return converter.convert(provider, iid, source, target, year)

    async def update(
        self,
        provider: Provider | None = None,
        iid: InstrumentId | None = None,
        md: MarketData | None = None,
    ) -> DataUpdateResult:
        if provider is not None:
            providers = [provider]
        else:
            if iid is not None or md is not None:
                raise ValueError(
                    "Cannot specify 'iid' or 'md' without 'provider'"
                )
            providers = self._stored_providers()

        updated: list[DataUpdateItem] = []
        for item in providers:
            prefix = DataKey(item, iid, md)
            gate = self._gate_svc.history_gate(item)
            await gate.connect()
            try:
                updater = DataUpdater(self._storage, gate)
                res = await updater.update(prefix)
                updated.extend(res.items)
            finally:
                await gate.disconnect()

        return DataUpdateResult(tuple(updated))

    async def sync(
        self,
        force: bool = False,
        status: bool = False,
    ) -> DataSyncResult:
        syncer = DataSyncer(self._storage, self._gate_svc)

        return await syncer.sync(self._wsp.data, force=force, status=status)

    def prune(self) -> DataPruneResult:
        allowed = set(self._wsp.data.providers)

        removed = tuple(
            (key, self._storage.size(key))
            for key in self._storage.keys()
            if key.provider not in allowed
        )

        for provider in self._stored_providers():
            if provider not in allowed:
                self._storage.delete(DataKey(provider))

        return DataPruneResult(removed)

    def delete(
        self,
        provider: Provider | None = None,
        iid: InstrumentId | None = None,
        md: MarketData | None = None,
        year: Year | None = None,
        day: Day | None = None,
    ) -> DataDeleteResult:
        key = DataKey(provider, iid, md, year, day)
        existed = self._storage.is_exist(key)
        if existed:
            self._storage.delete(key)

        return DataDeleteResult(key, existed)

    def _stored_providers(self) -> list[Provider]:
        # TODO: обходить 1700 ключей чтобы получить список из 1-2 провайдеров
        # это дичь, надо завести в сторедже метод более эффективный
        unique = dict.fromkeys(
            key.provider
            for key in self._storage.keys()
            if key.provider is not None
        )

        return list(unique)
