# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.chart.chart import Chart
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.data.df import DfMapper
from avin.domain.data.market_data import MarketData
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey


class DataLoader:
    def __init__(
        self,
        info: InstrumentInfo,
        storage: DataStorage,
    ) -> None:
        self._info = info
        self._storage = storage

    def load_chart(self, tf: TimeFrame, bars: int) -> Chart:
        md_key = DataKey(
            self._info.provider,
            self._info.symbol,
            MarketData.bar_from_tf(tf),
        )
        df = self._storage.load_last_rows(md_key, bars)
        if df is None:
            raise LookupError(
                f"No bars found for '{self._info.symbol}' ({tf})"
            )

        return Chart(self._info.iid, tf, DfMapper.to_bars(df))

    def load_chart_days(self, tf: TimeFrame, days: int) -> Chart:
        md_key = DataKey(
            self._info.provider,
            self._info.symbol,
            MarketData.bar_from_tf(tf),
        )
        df = self._storage.load_last_days(md_key, days)
        if df is None:
            raise LookupError(
                f"No bars found for '{self._info.symbol}' ({tf})"
            )

        return Chart(self._info.iid, tf, DfMapper.to_bars(df))

    def load_chart_range(self, tf: TimeFrame, tr: TimeRange) -> Chart:
        md_key = DataKey(
            self._info.provider,
            self._info.symbol,
            MarketData.bar_from_tf(tf),
        )
        df = self._storage.load_range(md_key, tr)
        if df is None:
            raise LookupError(
                f"No bars found for '{self._info.symbol}' ({tf}) in {tr}"
            )

        return Chart(self._info.iid, tf, DfMapper.to_bars(df))

    def load_ticks(self, ticks: int) -> list[Tick]:
        md_key = DataKey(
            self._info.provider,
            self._info.symbol,
            MarketData.TICK,
        )
        df = self._storage.load_last_rows(md_key, ticks)
        if df is None:
            raise LookupError(f"No ticks found for '{self._info.symbol}'")

        return DfMapper.to_ticks(df)

    def load_ticks_days(self, days: int) -> list[Tick]:
        md_key = DataKey(
            self._info.provider,
            self._info.symbol,
            MarketData.TICK,
        )
        df = self._storage.load_last_days(md_key, days)
        if df is None:
            raise LookupError(f"No ticks found for '{self._info.symbol}'")

        return DfMapper.to_ticks(df)

    def load_ticks_range(self, tr: TimeRange) -> list[Tick]:
        md_key = DataKey(
            self._info.provider,
            self._info.symbol,
            MarketData.TICK,
        )
        df = self._storage.load_range(md_key, tr)
        if df is None:
            raise LookupError(
                f"No ticks found for '{self._info.symbol}' in {tr}"
            )

        return DfMapper.to_ticks(df)
