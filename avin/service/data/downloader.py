# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging

from avin.domain.data.bar_pack import BarPack
from avin.domain.data.market_data import MarketData
from avin.domain.data.tick_pack import TickPack
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.day import Day
from avin.domain.time.time_range import TimeRange
from avin.domain.time.year import Year
from avin.gateway.protocol import HistoryGate
from avin.service.data.result import DataDownloadResult
from avin.service.df import DfMapper
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey

log = logging.getLogger(__name__)


class DataDownloader:
    def __init__(
        self,
        storage: DataStorage,
        gate: HistoryGate,
    ) -> None:
        self._storage = storage
        self._gate = gate

    async def download(
        self,
        iid: InstrumentId,
        md: MarketData,
        year: Year | None = None,
    ) -> DataDownloadResult:
        provider = self._gate.provider
        avail_data = await self._gate.available_data()
        if md not in avail_data:
            raise ValueError(f"{provider} does not support {md}")

        full_range = await self._gate.available_range(iid, md)
        if full_range is None:
            return DataDownloadResult(provider, iid, md, ())

        if year is not None:
            effective = full_range.intersect(TimeRange.from_year(year))
        else:
            effective = full_range

        if effective is None:
            return DataDownloadResult(provider, iid, md, ())

        if md.is_bar:
            return await self._download_bars(iid, md, effective)

        if md.is_tick:
            return await self._download_ticks(iid, md, effective)

        raise NotImplementedError(f"Download for {md} is not implemented")

    async def _download_bars(
        self,
        iid: InstrumentId,
        md: MarketData,
        time_range: TimeRange,
    ) -> DataDownloadResult:
        provider = self._gate.provider
        tf = md.to_tf()
        saved_packs: list[BarPack] = []

        for tr in time_range.split_by_years():
            bars = await self._gate.fetch_bars(iid, tf, tr)
            if not bars:
                log.warning(f"No data for {provider} {iid} {tf} {tr}")
                continue

            year = Year.from_time(tr.begin)
            pack = BarPack(tf, year, bars)
            key = DataKey(provider, iid, md, year)
            self._storage.save_file(key, DfMapper.from_bars(pack))

            saved_packs.append(pack)

        return DataDownloadResult(provider, iid, md, tuple(saved_packs))

    async def _download_ticks(
        self,
        iid: InstrumentId,
        md: MarketData,
        time_range: TimeRange,
    ) -> DataDownloadResult:
        provider = self._gate.provider
        saved_packs: list[TickPack] = []

        for tr in time_range.split_by_days():
            ticks = await self._gate.fetch_ticks(iid, tr)
            if not ticks:
                log.warning(f"No data for {provider} {iid} {md} {tr}")
                continue

            day = Day.from_time(tr.begin)
            pack = TickPack(day, ticks)
            key = DataKey(provider, iid, md, day.year, day)
            self._storage.save_file(key, DfMapper.from_ticks(pack))

            saved_packs.append(pack)

        return DataDownloadResult(provider, iid, md, tuple(saved_packs))
