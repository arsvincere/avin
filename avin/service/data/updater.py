# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

import polars as pl

from avin.domain.chrono.day import Day
from avin.domain.chrono.time import Time
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.year import Year
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.market_data import MarketData
from avin.domain.data.tick_pack import TickPack
from avin.domain.instrument.symbol import Symbol
from avin.domain.port.history import HistoryPort
from avin.service.data.result import DataUpdateItem, DataUpdateResult
from avin.service.df import DfMapper
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey

log = logging.getLogger(__name__)


class DataUpdater:
    def __init__(
        self,
        storage: DataStorage,
        gate: HistoryPort,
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
        avail_data = self._gate.available_data
        items: list[DataUpdateItem] = []

        for md_key in md_keys:
            p, symbol, md = md_key.as_provider_symbol_md()
            if md not in avail_data:
                log.info(
                    f"Skipped update for {p} {symbol} {md}: "
                    "not supported directly by provider"
                )
                continue

            if md.is_bar:
                items.extend(await self._update_bars(symbol, md))
            elif md.is_tick:
                items.extend(await self._update_ticks(symbol, md))
            else:
                raise NotImplementedError(f"Update {md} is not implemented")

        return DataUpdateResult(tuple(items))

    async def _update_bars(
        self, symbol: Symbol, md: MarketData
    ) -> list[DataUpdateItem]:
        provider = self._gate.provider
        md_key = DataKey(provider, symbol, md)
        last_t = self._storage.last_time(md_key)
        assert last_t is not None

        tf = md.to_tf()
        begin = tf.end_frame(last_t)
        end = tf.begin_frame(Time.now())

        if begin >= end:
            return []

        items: list[DataUpdateItem] = []
        for tr in TimeRange(begin, end).split_by_years():
            bars = await self._gate.fetch_bars(symbol, tf, tr)
            if not bars:
                log.warning(f"No new data for {provider} {symbol} {tf} {tr}")
                continue

            year = Year.from_time(tr.begin)
            pack = BarPack(tf, year, bars)
            year_key = DataKey(provider, symbol, md, year)
            df = DfMapper.from_bars(pack)

            if self._storage.is_exist(year_key):
                old_df = self._storage.load_file(year_key)
                df = pl.concat([old_df, df])

            self._storage.save_file(year_key, df)
            items.append(
                DataUpdateItem(provider, symbol, md, str(year), len(pack))
            )

        return items

    async def _update_ticks(
        self, symbol: Symbol, md: MarketData
    ) -> list[DataUpdateItem]:
        provider = self._gate.provider
        md_key = DataKey(provider, symbol, md)
        last_t = self._storage.last_time(md_key)
        assert last_t is not None

        begin = Day.from_time(last_t).next().begin
        end = Day.from_time(Time.now()).begin
        if begin >= end:
            return []

        items: list[DataUpdateItem] = []
        for tr in TimeRange(begin, end).split_by_days():
            ticks = await self._gate.fetch_ticks(symbol, tr)
            if not ticks:
                log.warning(f"No new ticks for {provider} {symbol} {tr}")
                continue

            day = Day.from_time(tr.begin)
            pack = TickPack(day, ticks)
            day_key = DataKey(provider, symbol, md, day.year, day)
            self._storage.save_file(day_key, DfMapper.from_ticks(pack))
            items.append(
                DataUpdateItem(provider, symbol, md, str(day), len(pack))
            )

        return items


def _collect_md_keys(file_keys: list[DataKey]) -> list[DataKey]:
    unique_md_keys = dict.fromkeys(
        DataKey(k.provider, k.symbol, k.md) for k in file_keys
    )

    return list(unique_md_keys)
