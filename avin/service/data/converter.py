# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Iterable

from avin.domain.chart.bar import Bar
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.chrono.year import Year
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.symbol import Symbol
from avin.service.data.result import DataConvertResult
from avin.service.df import DfMapper
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey


class DataConverter:
    def __init__(self, storage: DataStorage) -> None:
        self._storage = storage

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

        if year is not None:
            src_key = DataKey(provider, symbol, source, year)
            years = [year] if self._storage.is_exist(src_key) else []
        else:
            md_key = DataKey(provider, symbol, source)
            years = self._storage.available_years(md_key)

        if not years:
            return DataConvertResult(provider, symbol, source, target, ())

        if source.is_bar and target.is_bar:
            return self._convert_bars(provider, symbol, source, target, years)
        if source.is_tick:
            return self._convert_ticks(
                provider, symbol, source, target, years
            )

        raise NotImplementedError(
            f"Conversion from {source} to {target} is not implemented"
        )

    def _convert_bars(
        self,
        provider: Provider,
        symbol: Symbol,
        source: MarketData,
        target: MarketData,
        years: list[Year],
    ) -> DataConvertResult:
        in_tf = source.to_tf()
        out_tf = target.to_tf()

        converted: list[tuple[Year, int]] = []
        for y in years:
            src_key = DataKey(provider, symbol, source, y)
            bars = DfMapper.to_bars(self._storage.load_file(src_key))
            out_bars = _convert_bars(bars, in_tf, out_tf)

            pack = BarPack(out_tf, y, out_bars)
            dst_key = DataKey(provider, symbol, target, y)
            self._storage.save_file(dst_key, DfMapper.from_bars(pack))
            converted.append((y, len(pack)))

        return DataConvertResult(
            provider, symbol, source, target, tuple(converted)
        )

    def _convert_ticks(
        self,
        provider: Provider,
        symbol: Symbol,
        source: MarketData,
        target: MarketData,
        years: list[Year],
    ) -> DataConvertResult:
        raise NotImplementedError("Ticks conversion is not implemented yet")


def _convert_bars(
    bars: Iterable[Bar],
    in_tf: TimeFrame,
    out_tf: TimeFrame,
) -> list[Bar]:
    raise NotImplementedError("Bar conversion is not implemented yet")


def _convert_ticks(
    ticks: Iterable[object],
    out_md: MarketData,
) -> list[object]:
    raise NotImplementedError("Tick conversion is not implemented yet")
