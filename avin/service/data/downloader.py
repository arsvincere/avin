# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.domain.chrono.day import Day
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.year import Year
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.market_data import MarketData
from avin.domain.data.tick_pack import TickPack
from avin.domain.instrument.symbol import Symbol
from avin.domain.port.history import HistoryPort
from avin.service.data.result import DataDownloadResult
from avin.service.df import DfMapper
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey

log = logging.getLogger(__name__)


class DataDownloader:
    def __init__(
        self,
        storage: DataStorage,
        gate: HistoryPort,
    ) -> None:
        self._storage = storage
        self._gate = gate

    async def download(
        self,
        symbol: Symbol,
        md: MarketData,
        year: Year | None = None,
    ) -> DataDownloadResult:
        provider = self._gate.provider
        avail_data = self._gate.available_data
        if md not in avail_data:
            raise ValueError(f"{provider} does not support {md}")

        full_range = await self._gate.available_range(symbol, md)
        if full_range is None:
            return DataDownloadResult(provider, symbol, md, ())

        if year is not None:
            effective = full_range.intersect(TimeRange.from_year(year))
        else:
            effective = full_range

        if effective is None:
            return DataDownloadResult(provider, symbol, md, ())

        if md.is_bar:
            return await self._download_bars(symbol, md, effective)

        if md.is_tick:
            return await self._download_ticks(symbol, md, effective)

        raise NotImplementedError(f"Download for {md} is not implemented")

    async def _download_bars(
        self,
        symbol: Symbol,
        md: MarketData,
        time_range: TimeRange,
    ) -> DataDownloadResult:
        provider = self._gate.provider
        tf = md.to_tf()
        saved_packs: list[BarPack] = []

        for tr in time_range.split_by_years():
            bars = await self._gate.fetch_bars(symbol, tf, tr)
            if not bars:
                log.warning(f"No data for {provider} {symbol} {tf} {tr}")
                continue

            year = Year.from_time(tr.begin)
            pack = BarPack(tf, year, bars)
            key = DataKey(provider, symbol, md, year)
            self._storage.save_file(key, DfMapper.from_bars(pack))

            saved_packs.append(pack)

        return DataDownloadResult(provider, symbol, md, tuple(saved_packs))

    async def _download_ticks(
        self,
        symbol: Symbol,
        md: MarketData,
        time_range: TimeRange,
    ) -> DataDownloadResult:
        provider = self._gate.provider
        saved_packs: list[TickPack] = []

        for tr in time_range.split_by_days():
            ticks = await self._gate.fetch_ticks(symbol, tr)
            if not ticks:
                log.warning(f"No data for {provider} {symbol} {md} {tr}")
                continue

            day = Day.from_time(tr.begin)
            pack = TickPack(day, ticks)
            key = DataKey(provider, symbol, md, day.year, day)
            self._storage.save_file(key, DfMapper.from_ticks(pack))

            saved_packs.append(pack)

        return DataDownloadResult(provider, symbol, md, tuple(saved_packs))
