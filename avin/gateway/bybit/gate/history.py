# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
from typing import Any

from avin.domain.chart.bar import Bar
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time.time import DAY, Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.bybit.mapper.facade import Mapper
from avin.gateway.bybit.transport.http import BybitHttp

log = logging.getLogger(__name__)


# TODO: тут надо тоже делать локальный кеш инструментов а то 5 минут
# идет построение SyncPlan в дата сервисе... Или перестать вообще
# для этого дергать бабит... но никто кроме бабита не знает
# структуру raw_info... так что видимо все таки делать тут кеш
# и в реал тайме понадобится.
# Потом решить...
class BybitHistory:
    def __init__(self, http: BybitHttp) -> None:
        self._http = http

    @property
    def provider(self) -> Provider:
        return Provider.BYBIT

    @property
    def available_data(self) -> set[MarketData]:
        return set(_AVAILABLE_DATA)

    async def available_range(
        self, iid: InstrumentId, md: MarketData
    ) -> TimeRange | None:
        if md not in _AVAILABLE_DATA:
            raise ValueError(f"Unsupported Bybit market data: {md}")

        begin = await self._first_available_time(iid)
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

    async def fetch_info(self, iid: InstrumentId) -> InstrumentInfo | None:
        bybit_cat = Mapper.to_bybit_category(iid.category)
        result = await self._http.fetch_raw_instruments(
            category=bybit_cat,
            symbol=str(iid.ticker),
        )
        raw_list: list[dict[str, Any]] = result.get("list", [])
        if not raw_list:
            return None

        match iid.category:
            case Category.SPOT:
                items = Mapper.from_bybit_spot(raw_list)
            case Category.PERPETUAL:
                items = Mapper.from_bybit_perp(raw_list)
            case _:
                raise ValueError(
                    f"Unsupported Bybit category: {iid.category}"
                )

        return items[0] if items else None

    async def fetch_instruments(self) -> list[InstrumentInfo]:
        spots = await self._fetch_spot_instruments()
        perps = await self._fetch_perp_instruments()

        return [*spots, *perps]

    async def fetch_bars(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        time_range: TimeRange,
    ) -> list[Bar]:
        if time_range.is_empty:
            return []

        category = Mapper.to_bybit_category(iid.category)
        symbol = str(iid.ticker)
        interval = Mapper.to_bybit_tf(tf)
        start_ms = Mapper.to_bybit_time(time_range.begin)
        end_ms = Mapper.to_bybit_time(time_range.end) - 1

        if start_ms > end_ms:
            return []

        raw_bars: list[list[str]] = []
        current_end = end_ms

        while current_end >= start_ms:
            batch = await self._http.fetch_raw_bars(
                category=category,
                symbol=symbol,
                interval=interval,
                start=start_ms,
                end=current_end,
                limit=_BAR_LIMIT,
            )
            if not batch:
                break

            raw_bars.extend(batch)
            oldest_ms = int(batch[-1][0])
            if oldest_ms <= start_ms:
                break

            current_end = oldest_ms - 1

        return Mapper.from_bybit_bars(raw_bars)

    async def fetch_ticks(
        self, iid: InstrumentId, time_range: TimeRange
    ) -> list[Tick]:
        if time_range.is_empty:
            return []

        ticks: list[Tick] = []
        day_begin = TimeFrame.DAY.begin_frame(time_range.begin)

        while day_begin < time_range.end:
            url = _ticks_day_url(iid, day_begin)
            raw_csv = await self._http.fetch_raw_ticks_csv(url)
            if raw_csv is not None:
                day_ticks = _parse_day_ticks(iid.category, raw_csv)
                for tick in day_ticks:
                    if tick.time in time_range:
                        ticks.append(tick)

            day_begin = Time(day_begin.ts + DAY)

        return ticks

    async def _first_available_time(self, iid: InstrumentId) -> Time:
        info = await self.fetch_info(iid)
        if info is not None and iid.category is Category.PERPETUAL:
            launch_ms = info.raw_info.get("launchTime")
            if launch_ms is not None and int(launch_ms) > 0:
                return Mapper.from_bybit_time(launch_ms)

        if iid.category is Category.PERPETUAL:
            return _BYBIT_LAUNCH_TIME

        return _BYBIT_SPOT_LAUNCH_TIME

    async def _fetch_spot_instruments(self) -> list[InstrumentInfo]:
        bybit_cat = Mapper.to_bybit_category(Category.SPOT)
        result = await self._http.fetch_raw_instruments(category=bybit_cat)
        raw_list: list[dict[str, Any]] = result.get("list", [])

        return Mapper.from_bybit_spot(raw_list)

    async def _fetch_perp_instruments(self) -> list[InstrumentInfo]:
        bybit_cat = Mapper.to_bybit_category(Category.PERPETUAL)
        raw_list: list[dict[str, Any]] = []
        cursor = ""

        while True:
            result = await self._http.fetch_raw_instruments(
                category=bybit_cat,
                cursor=cursor,
                limit=_INSTRUMENT_LIMIT,
            )
            raw_list.extend(result.get("list", []))
            cursor = str(result.get("nextPageCursor", ""))
            if not cursor:
                break

        return Mapper.from_bybit_perp(raw_list)


def _ticks_day_url(iid: InstrumentId, day: Time) -> str:
    symbol = str(iid.ticker)
    date_str = day.dt().strftime("%Y-%m-%d")

    match iid.category:
        case Category.PERPETUAL:
            return f"{_TICKS_URL}/trading/{symbol}/{symbol}{date_str}.csv.gz"
        case Category.SPOT:
            return f"{_TICKS_URL}/spot/{symbol}/{symbol}_{date_str}.csv.gz"
        case _:
            raise ValueError(f"Unsupported Bybit category: {iid.category}")


def _parse_day_ticks(category: Category, raw_csv: str) -> list[Tick]:
    match category:
        case Category.PERPETUAL:
            return Mapper.from_bybit_perp_ticks(raw_csv)
        case Category.SPOT:
            return Mapper.from_bybit_spot_ticks(raw_csv)
        case _:
            raise ValueError(f"Unsupported Bybit category: {category}")


_BAR_LIMIT = 1000
_INSTRUMENT_LIMIT = 1000
_BYBIT_LAUNCH_TIME = Time.from_str("2018-03-01")
_BYBIT_SPOT_LAUNCH_TIME = Time.from_str("2021-07-01")
_TICKS_URL = "https://public.bybit.com"
_AVAILABLE_DATA: set[MarketData] = {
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
