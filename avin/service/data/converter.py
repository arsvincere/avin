# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Iterable

from avin.domain.chart.bar import Bar
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.chrono.year import Year
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.df import DfMapper
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.symbol import Symbol
from avin.service.data.result import DataConvertResult
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey


class DataConverter:
    def __init__(self, storage: DataStorage) -> None:
        self._storage = storage

    def convert_bar(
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

        return self._convert_bar(provider, symbol, source, target, years)

    def _convert_bar(
        self,
        provider: Provider,
        symbol: Symbol,
        source: MarketData,
        target: MarketData,
        years: list[Year],
    ) -> DataConvertResult:
        src_tf = source.to_tf()
        out_tf = target.to_tf()

        converted: list[tuple[Year, int]] = []
        for y in years:
            src_key = DataKey(provider, symbol, source, y)
            bars = DfMapper.to_bars(self._storage.load_file(src_key))
            out_bars = _convert_bar(bars, src_tf, out_tf)
            if not out_bars:
                continue

            pack = BarPack(out_tf, y, out_bars)
            dst_key = DataKey(provider, symbol, target, y)
            self._storage.save_file(dst_key, DfMapper.from_bars(pack))
            converted.append((y, len(pack)))

        return DataConvertResult(
            provider, symbol, source, target, tuple(converted)
        )

    def _convert_tick(
        self,
        provider: Provider,
        symbol: Symbol,
        source: MarketData,
        target: MarketData,
        years: list[Year],
    ) -> DataConvertResult:
        raise NotImplementedError("Ticks conversion is not implemented yet")


def _convert_bar(
    bars: list[Bar],
    src_tf: TimeFrame,
    out_tf: TimeFrame,
) -> list[Bar]:
    iterator = iter(bars)
    first = next(iterator, None)
    assert first is not None

    result: list[Bar] = []
    frame_begin = out_tf.begin_frame(first.time)
    frame_end = out_tf.end_frame(first.time)
    current = Bar(
        time=frame_begin,
        open=first.open,
        high=first.high,
        low=first.low,
        close=first.close,
        volume=first.volume,
    )
    last = first

    for bar in iterator:
        last = bar
        if bar.time < frame_end:
            current = Bar.join(current, bar)
            continue

        result.append(current)
        frame_begin = out_tf.begin_frame(bar.time)
        frame_end = out_tf.end_frame(bar.time)
        current = Bar(
            time=frame_begin,
            open=bar.open,
            high=bar.high,
            low=bar.low,
            close=bar.close,
            volume=bar.volume,
        )

    if frame_end <= src_tf.end_frame(last.time):
        result.append(current)

    return result


def _convert_tick(
    ticks: Iterable[object],
    out_md: MarketData,
) -> list[object]:
    raise NotImplementedError("Tick conversion is not implemented yet")
