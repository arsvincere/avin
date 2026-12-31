# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import polars as pl

from avin.domain.chart.bar import Bar
from avin.domain.chrono.time import DAY, Time
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.data.df import DfMapper
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.symbol import Symbol
from avin.domain.port.cache import InstrumentsCache
from avin.transport.bybit.inbound._mapper import InMapper
from avin.transport.bybit.inbound.bar import BybitHttpBarResponse
from avin.transport.bybit.inbound.tick import BybitHttpTickCsv
from avin.transport.bybit.outbound._mapper import OutMapper
from avin.transport.bybit.wire.http import BybitHttp


class BybitData:
    def __init__(
        self, http: BybitHttp, cache: InstrumentsCache | None
    ) -> None:
        self._http = http
        self._cache = cache

    @property
    def available_data(self) -> frozenset[MarketData]:
        return _AVAILABLE_DATA

    async def available_range(
        self, symbol: Symbol, md: MarketData
    ) -> TimeRange | None:
        if md not in _AVAILABLE_DATA:
            raise ValueError(f"Unsupported Bybit market data: {md}")

        begin = await self._first_available_time(symbol)
        now = Time.now()
        if md.is_bar:
            end = md.to_tf().begin_frame(now)
        elif md.is_tick:
            end = TimeFrame.DAY.begin_frame(now)
        else:
            raise NotImplementedError()

        if begin >= end:
            return None

        return TimeRange(begin, end)

    async def fetch_bars(
        self,
        symbol: Symbol,
        tf: TimeFrame,
        time_range: TimeRange,
    ) -> list[Bar]:
        if time_range.is_empty:
            return []

        category = OutMapper.category(symbol.category)
        ticker = str(symbol.ticker)
        interval = OutMapper.timeframe(tf)
        start_ms = OutMapper.time(time_range.begin)
        end_ms = OutMapper.time(time_range.end) - 1

        if start_ms > end_ms:
            return []

        raw_bars: list[list[str]] = []
        current_end = end_ms

        while current_end >= start_ms:
            resp = await self._http.fetch_bars(
                category=category,
                ticker=ticker,
                interval=interval,
                start=start_ms,
                end=current_end,
                limit=_BAR_LIMIT,
            )
            if not resp.items:
                break

            raw_bars.extend(resp.items)
            oldest_ms = int(resp.items[-1][0])
            if oldest_ms <= start_ms:
                break

            current_end = oldest_ms - 1

        return BybitHttpBarResponse.from_list(raw_bars)

    async def fetch_ticks(
        self, symbol: Symbol, time_range: TimeRange
    ) -> pl.DataFrame:
        if time_range.is_empty:
            return pl.DataFrame(schema=DfMapper.TICK_SCHEMA)

        frames: list[pl.DataFrame] = []
        day_begin = TimeFrame.DAY.begin_frame(time_range.begin)

        while day_begin < time_range.end:
            url = _ticks_day_url(symbol, day_begin)
            raw_csv = await self._http.fetch_ticks_csv(url)
            if raw_csv is not None:
                df = _parse_day_ticks(symbol.category, raw_csv)
                df = df.filter(  # type: ignore
                    (pl.col("timestamp") >= time_range.begin.ts)
                    & (pl.col("timestamp") < time_range.end.ts)
                )
                if not df.is_empty():
                    frames.append(df)

            day_begin = Time(day_begin.ts + DAY)

        if not frames:
            return pl.DataFrame(schema=DfMapper.TICK_SCHEMA)

        return pl.concat(frames)

    async def _first_available_time(self, symbol: Symbol) -> Time:
        info = await self._fetch_info(symbol)
        if info is not None and symbol.category is Category.PERPETUAL:
            launch_ms = info.raw_info.get("launchTime")
            if launch_ms is not None and int(launch_ms) > 0:
                return InMapper.time(launch_ms)

        if symbol.category is Category.PERPETUAL:
            return _BYBIT_LAUNCH_TIME

        return _BYBIT_SPOT_LAUNCH_TIME

    async def _fetch_info(self, symbol: Symbol) -> InstrumentInfo | None:
        if self._cache is not None:
            iid = InstrumentId(Provider.BYBIT, symbol)
            try:
                return self._cache.get_info(iid)
            except LookupError:
                pass

        bybit_cat = OutMapper.category(symbol.category)
        resp = await self._http.fetch_instruments(
            category=bybit_cat,
            ticker=str(symbol.ticker),
        )
        items = resp.to_instruments()

        return items[0] if items else None


def _ticks_day_url(symbol: Symbol, day: Time) -> str:
    ticker = str(symbol.ticker)
    date_str = day.dt().strftime("%Y-%m-%d")

    match symbol.category:
        case Category.PERPETUAL:
            return f"{_TICKS_URL}/trading/{ticker}/{ticker}{date_str}.csv.gz"
        case Category.SPOT:
            return f"{_TICKS_URL}/spot/{ticker}/{ticker}_{date_str}.csv.gz"
        case _:
            raise ValueError(f"Unsupported Bybit category: {symbol.category}")


def _parse_day_ticks(category: Category, raw_csv: bytes) -> pl.DataFrame:
    match category:
        case Category.PERPETUAL:
            return BybitHttpTickCsv.from_perp_csv(raw_csv)
        case Category.SPOT:
            return BybitHttpTickCsv.from_spot_csv(raw_csv)
        case _:
            raise ValueError(f"Unsupported Bybit category: {category}")


_BYBIT_LAUNCH_TIME = Time.from_str("2018-03-01")
_BYBIT_SPOT_LAUNCH_TIME = Time.from_str("2021-07-01")
_BAR_LIMIT = 1000
_TICKS_URL = "https://public.bybit.com"
_AVAILABLE_DATA: frozenset[MarketData] = frozenset(
    {
        MarketData.BAR_1M,
        MarketData.BAR_5M,
        MarketData.BAR_15M,
        MarketData.BAR_1H,
        MarketData.BAR_4H,
        MarketData.BAR_DAY,
        MarketData.BAR_WEEK,
        MarketData.BAR_MONTH,
        MarketData.TICK,
    }
)
