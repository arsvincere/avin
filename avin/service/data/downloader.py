# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import gc
import logging

from avin.domain.chrono.day import Day
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.year import Year
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.df import DfMapper
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.symbol import Symbol
from avin.domain.port.history import HistoryPort
from avin.service.data.result import DataDownloadResult
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey

log = logging.getLogger(__name__)


class DataDownloader:
    def __init__(
        self,
        storage: DataStorage,
        port: HistoryPort,
    ) -> None:
        self._storage = storage
        self._port = port

    async def download_bar(
        self,
        symbol: Symbol,
        md: MarketData,
        year: Year | None,
    ) -> DataDownloadResult:
        assert md.is_bar
        provider = self._port.provider
        tr = TimeRange.from_year(year) if year is not None else None
        effective = await self._effective_range(symbol, md, tr)
        if effective is None:
            return DataDownloadResult(provider, symbol, md)

        return await self._download_bars(symbol, md, effective)

    async def download_tick_year(
        self,
        symbol: Symbol,
        year: Year | None,
    ) -> DataDownloadResult:
        provider = self._port.provider
        md = MarketData.TICK
        tr = TimeRange.from_year(year) if year is not None else None
        effective = await self._effective_range(symbol, md, tr)
        if effective is None:
            return DataDownloadResult(provider, symbol, md)

        return await self._download_tick(symbol, md, effective)

    async def download_tick_day(
        self,
        symbol: Symbol,
        day: Day | None,
    ) -> DataDownloadResult:
        provider = self._port.provider
        md = MarketData.TICK
        tr = TimeRange.from_day(day) if day is not None else None
        effective = await self._effective_range(symbol, md, tr)
        if effective is None:
            return DataDownloadResult(provider, symbol, md)

        return await self._download_tick(symbol, md, effective)

    async def _effective_range(
        self,
        symbol: Symbol,
        md: MarketData,
        tr: TimeRange | None,
    ) -> TimeRange | None:
        provider = self._port.provider
        if md not in self._port.available_data:
            raise ValueError(f"{provider} does not support {md}")

        full_range = await self._port.available_range(symbol, md)
        if full_range is None:
            return None

        if tr is None:
            return full_range

        return full_range.intersect(tr)

    async def _download_bars(
        self,
        symbol: Symbol,
        md: MarketData,
        time_range: TimeRange,
    ) -> DataDownloadResult:
        provider = self._port.provider
        tf = md.to_tf()
        result = DataDownloadResult(provider, symbol, md)

        for tr in time_range.split_by_years():
            bars = await self._port.fetch_bars(symbol, tf, tr)
            if not bars:
                log.warning(f"No data for {provider} {symbol} {tf} {tr}")
                continue

            year = Year.from_time(tr.begin)
            pack = BarPack(tf, year, bars)
            key = DataKey(provider, symbol, md, year)
            self._storage.save_file(key, DfMapper.from_bars(pack))

            result.add_bar_pack(pack)

        return result

    async def _download_tick(
        self,
        symbol: Symbol,
        md: MarketData,
        time_range: TimeRange,
    ) -> DataDownloadResult:
        provider = self._port.provider
        result = DataDownloadResult(provider, symbol, md)

        for tr in time_range.split_by_days():
            df = await self._port.fetch_ticks(symbol, tr)
            if df.is_empty():
                log.warning(f"No data for {provider} {symbol} {md} {tr}")
                continue

            day = Day.from_time(tr.begin)
            # pack = TickPack(day, ticks)
            key = DataKey(provider, symbol, md, day.year, day)
            # self._storage.save_file(key, DfMapper.from_ticks(pack))
            self._storage.save_file(key, df)

            result.add_tick_df(day, df)

            del df
            gc.collect()

        return result
