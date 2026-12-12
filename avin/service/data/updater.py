# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging

import polars as pl

from avin.domain.data.bar_pack import BarPack
from avin.domain.data.market_data import MarketData
from avin.domain.data.tick_pack import TickPack
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.day import Day
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.year import Year
from avin.gateway.protocol import HistoryGate
from avin.service.data.result import DataUpdateItem, DataUpdateResult
from avin.service.df import DfMapper
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey

log = logging.getLogger(__name__)


class DataUpdater:
    def __init__(
        self,
        storage: DataStorage,
        gate: HistoryGate,
    ) -> None:
        self._storage = storage
        self._gate = gate

    async def update(self, prefix: DataKey | None = None) -> DataUpdateResult:
        provider = self._gate.provider
        if prefix is not None and prefix.provider is not provider:
            raise ValueError(
                f"Gate provider {provider} does not match prefix '{prefix}'"
            )

        effective_prefix = DataKey(provider) if prefix is None else prefix
        file_keys = self._storage.keys(effective_prefix)
        md_keys = _collect_md_keys(file_keys)
        avail_data = await self._gate.available_data()
        items: list[DataUpdateItem] = []

        for md_key in md_keys:
            p, iid, md = md_key.as_provider_iid_md()
            if md not in avail_data:
                log.info(
                    f"Skipped update for {p} {iid} {md}: "
                    "not supported directly by provider"
                )
                continue

            if md.is_bar:
                items.extend(await self._update_bars(iid, md))
            elif md.is_tick:
                items.extend(await self._update_ticks(iid, md))
            else:
                raise NotImplementedError(f"Update {md} is not implemented")

        return DataUpdateResult(tuple(items))

    async def _update_bars(
        self, iid: InstrumentId, md: MarketData
    ) -> list[DataUpdateItem]:
        provider = self._gate.provider
        md_key = DataKey(provider, iid, md)
        last_t = self._storage.last_time(md_key)
        assert last_t is not None

        tf = md.to_tf()
        begin = tf.end_frame(last_t)
        end = tf.begin_frame(Time.now())

        if begin >= end:
            return []

        items: list[DataUpdateItem] = []
        for tr in TimeRange(begin, end).split_by_years():
            bars = await self._gate.fetch_bars(iid, tf, tr)
            if not bars:
                log.warning(f"No new data for {provider} {iid} {tf} {tr}")
                continue

            year = Year.from_time(tr.begin)
            pack = BarPack(tf, year, bars)
            year_key = DataKey(provider, iid, md, year)
            df = DfMapper.from_bars(pack)

            if self._storage.is_exist(year_key):
                old_df = self._storage.load_file(year_key)
                df = pl.concat([old_df, df])

            self._storage.save_file(year_key, df)
            items.append(
                DataUpdateItem(provider, iid, md, str(year), len(pack))
            )

        return items

    async def _update_ticks(
        self, iid: InstrumentId, md: MarketData
    ) -> list[DataUpdateItem]:
        provider = self._gate.provider
        md_key = DataKey(provider, iid, md)
        last_t = self._storage.last_time(md_key)
        assert last_t is not None

        begin = Day.from_time(last_t).next().begin
        end = Day.from_time(Time.now()).begin
        if begin >= end:
            return []

        items: list[DataUpdateItem] = []
        for tr in TimeRange(begin, end).split_by_days():
            ticks = await self._gate.fetch_ticks(iid, tr)
            if not ticks:
                log.warning(f"No new ticks for {provider} {iid} {tr}")
                continue

            day = Day.from_time(tr.begin)
            pack = TickPack(day, ticks)
            day_key = DataKey(provider, iid, md, day.year, day)
            self._storage.save_file(day_key, DfMapper.from_ticks(pack))
            items.append(
                DataUpdateItem(provider, iid, md, str(day), len(pack))
            )

        return items


def _collect_md_keys(file_keys: list[DataKey]) -> list[DataKey]:
    unique_md_keys = dict.fromkeys(
        DataKey(k.provider, k.iid, k.md) for k in file_keys
    )

    return list(unique_md_keys)
