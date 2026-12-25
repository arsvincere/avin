# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Any, cast

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import Symbol
from avin.domain.instrument.ticker import Ticker
from avin.domain.time.time import MILLI, SECOND, Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.bybit.bak.gate.history import (
    _BYBIT_LAUNCH_TIME,
    _BYBIT_SPOT_LAUNCH_TIME,
    BybitHistory,
    _parse_day_ticks,
    _ticks_day_url,
)
from avin.gateway.bybit.bak.transport.http import BybitHttp
from tests._factories.instrument import make_symbol
from tests._factories.time import make_range


class _StubHistoryHttp:
    def __init__(self) -> None:
        self.instruments_pages: list[dict[str, Any]] = []
        self.bars_batches: list[list[list[str]]] = []
        self.csv_by_url: dict[str, str | None] = {}
        self.bar_calls: list[dict[str, Any]] = []

    async def fetch_raw_instruments(
        self,
        category: str,
        symbol: str | None = None,
        cursor: str | None = None,
        limit: int = 1000,
    ) -> dict[str, Any]:
        if not self.instruments_pages:
            return {"list": []}
        return self.instruments_pages.pop(0)

    async def fetch_raw_bars(
        self,
        category: str,
        symbol: str,
        interval: str,
        start: int,
        end: int,
        limit: int,
    ) -> list[list[str]]:
        self.bar_calls.append(
            {
                "category": category,
                "symbol": symbol,
                "interval": interval,
                "start": start,
                "end": end,
                "limit": limit,
            }
        )
        if not self.bars_batches:
            return []
        return self.bars_batches.pop(0)

    async def fetch_ticks_csv(self, url: str) -> str | None:
        return self.csv_by_url.get(url)


def _make_history() -> tuple[BybitHistory, _StubHistoryHttp]:
    http = _StubHistoryHttp()
    return BybitHistory(cast(BybitHttp, http)), http


async def test_available_data_and_range() -> None:
    gate, http = _make_history()
    assert gate.provider is Provider.BYBIT

    avail = await gate.available_data()
    assert MarketData.BAR_1H in avail
    assert MarketData.TICK in avail

    with pytest.raises(ValueError, match="Unsupported Bybit market data"):
        await gate.available_range(
            make_symbol("BYBIT.PERPETUAL.BTCUSDT"), MarketData.BOOK
        )

    # Перпетуал с launchTime в raw_info
    launch_ms = Time.from_str("2022-05-01").ts // MILLI
    http.instruments_pages = [
        {
            "list": [
                {
                    "symbol": "BTCUSDT",
                    "quoteCoin": "USDT",
                    "status": "Trading",
                    "contractType": "LinearPerpetual",
                    "launchTime": str(launch_ms),
                    "priceFilter": {"tickSize": "0.1"},
                    "lotSizeFilter": {"qtyStep": "0.001"},
                }
            ]
        }
    ]
    tr_bar = await gate.available_range(
        make_symbol("BYBIT.PERPETUAL.BTCUSDT"), MarketData.BAR_1H
    )
    assert tr_bar is not None
    assert tr_bar.begin == Time.from_str("2022-05-01")

    # Перпетуал без информации (fallback к _BYBIT_LAUNCH_TIME)
    tr_perp_fallback = await gate.available_range(
        make_symbol("BYBIT.PERPETUAL.NEWUSDT"), MarketData.TICK
    )
    assert tr_perp_fallback is not None
    assert tr_perp_fallback.begin == _BYBIT_LAUNCH_TIME

    # Спот (fallback к _BYBIT_SPOT_LAUNCH_TIME)
    tr_spot = await gate.available_range(
        make_symbol("BYBIT.SPOT.BTCUSDT"), MarketData.BAR_DAY
    )
    assert tr_spot is not None
    assert tr_spot.begin == _BYBIT_SPOT_LAUNCH_TIME

    # Если launchTime в будущем -> begin >= end -> None
    future_ms = (Time.now().ts // MILLI) + 86_400_000 * 30
    http.instruments_pages = [
        {
            "list": [
                {
                    "symbol": "FUTUSDT",
                    "quoteCoin": "USDT",
                    "status": "Trading",
                    "contractType": "LinearPerpetual",
                    "launchTime": str(future_ms),
                    "priceFilter": {"tickSize": "0.1"},
                    "lotSizeFilter": {"qtyStep": "0.001"},
                }
            ]
        }
    ]
    assert (
        await gate.available_range(
            make_symbol("BYBIT.PERPETUAL.FUTUSDT"), MarketData.BAR_1H
        )
        is None
    )


async def test_fetch_info_and_fetch_instruments_pagination() -> None:
    gate, http = _make_history()

    assert await gate.fetch_info(make_symbol("BYBIT.PERPETUAL.UNKNOWN")) is None

    http.instruments_pages = [
        {
            "list": [
                {
                    "symbol": "BTCUSDT",
                    "quoteCoin": "USDT",
                    "status": "Trading",
                    "priceFilter": {"tickSize": "0.01"},
                    "lotSizeFilter": {"basePrecision": "0.00001"},
                }
            ]
        }
    ]
    spot_info = await gate.fetch_info(make_symbol("BYBIT.SPOT.BTCUSDT"))
    assert spot_info is not None
    assert spot_info.symbol == make_symbol("BYBIT.SPOT.BTCUSDT")

    # fetch_instruments: 1 страница spot + 2 страницы perp по cursor
    http.instruments_pages = [
        {
            "list": [
                {
                    "symbol": "BTCUSDT",
                    "quoteCoin": "USDT",
                    "status": "Trading",
                    "priceFilter": {"tickSize": "0.01"},
                    "lotSizeFilter": {"basePrecision": "0.00001"},
                }
            ]
        },
        {
            "list": [
                {
                    "symbol": "BTCUSDT",
                    "quoteCoin": "USDT",
                    "status": "Trading",
                    "contractType": "LinearPerpetual",
                    "priceFilter": {"tickSize": "0.1"},
                    "lotSizeFilter": {"qtyStep": "0.001"},
                }
            ],
            "nextPageCursor": "page_2",
        },
        {
            "list": [
                {
                    "symbol": "ETHUSDT",
                    "quoteCoin": "USDT",
                    "status": "Trading",
                    "contractType": "LinearPerpetual",
                    "priceFilter": {"tickSize": "0.01"},
                    "lotSizeFilter": {"qtyStep": "0.01"},
                }
            ],
            "nextPageCursor": "",
        },
    ]

    all_items = await gate.fetch_instruments()
    assert [i.symbol for i in all_items] == [
        make_symbol("BYBIT.SPOT.BTCUSDT"),
        make_symbol("BYBIT.PERPETUAL.BTCUSDT"),
        make_symbol("BYBIT.PERPETUAL.ETHUSDT"),
    ]


async def test_fetch_bars_pagination_and_empty_ranges() -> None:
    gate, http = _make_history()
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")

    t0 = Time.from_str("2026-01-01 00:00:00")
    assert await gate.fetch_bars(symbol, TimeFrame.H1, TimeRange(t0, t0)) == []

    # Диапазон меньше 1 мс (start_ms > end_ms)
    assert (
        await gate.fetch_bars(
            symbol, TimeFrame.H1, TimeRange(t0, Time(t0.ts + 1))
        )
        == []
    )

    # Пагинация назад: батч 1 возвращает 02:00 и 01:00,
    # батч 2 возвращает 00:00
    t1 = Time.from_str("2026-01-01 01:00:00")
    t2 = Time.from_str("2026-01-01 02:00:00")
    t3 = Time.from_str("2026-01-01 03:00:00")

    http.bars_batches = [
        [
            [str(t2.ts // MILLI), "102", "105", "101", "103", "10", "1000"],
            [str(t1.ts // MILLI), "101", "104", "100", "102", "10", "1000"],
        ],
        [
            [str(t0.ts // MILLI), "100", "103", "99", "101", "10", "1000"],
        ],
    ]

    bars = await gate.fetch_bars(symbol, TimeFrame.H1, TimeRange(t0, t3))
    assert [b.t for b in bars] == [t0, t1, t2]
    assert len(http.bar_calls) == 2

    # Пустой ответ биржи прерывает цикл
    http.bars_batches = [[]]
    assert await gate.fetch_bars(symbol, TimeFrame.H1, TimeRange(t0, t3)) == []


async def test_fetch_ticks_filters_range_and_handles_missing_days() -> None:
    gate, http = _make_history()
    perp_symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    spot_symbol = make_symbol("BYBIT.SPOT.BTCUSDT")

    t0 = Time.from_str("2026-01-01 00:00:00")
    assert await gate.fetch_ticks(perp_symbol, TimeRange(t0, t0)) == []

    day1 = Time.from_str("2026-01-01 00:00:00")
    day2 = Time.from_str("2026-01-02 00:00:00")
    url_day1 = _ticks_day_url(perp_symbol, day1)
    url_day2 = _ticks_day_url(perp_symbol, day2)

    t_before = (Time.from_str("2026-01-01 09:00:00").ts) // SECOND
    t_inside = (Time.from_str("2026-01-01 12:00:00").ts) // SECOND

    http.csv_by_url[url_day1] = (
        "timestamp,symbol,side,size,price,tickDirection,"
        "trdMatchID,grossValue,homeNotional,foreignNotional\n"
        f"{t_before},BTCUSDT,Buy,1.0,50000.0,PlusTick,1,0,1.0,50000.0\n"
        f"{t_inside},BTCUSDT,Sell,2.0,50100.0,MinusTick,2,0,2.0,100200.0\n"
    )
    http.csv_by_url[url_day2] = None

    tr = make_range("2026-01-01 10:00:00", "2026-01-02 05:00:00")
    ticks = await gate.fetch_ticks(perp_symbol, tr)
    assert len(ticks) == 1
    assert ticks[0].price == 50100.0

    # Проверка spot URL и парсера
    spot_url = _ticks_day_url(spot_symbol, day1)
    assert spot_url.endswith("/spot/BTCUSDT/BTCUSDT_2026-01-01.csv.gz")
    t_spot_ms = Time.from_str("2026-01-01 12:00:00").ts // MILLI
    http.csv_by_url[spot_url] = (
        f"id,timestamp,price,volume,side\n1,{t_spot_ms},50000.0,0.5,Buy\n"
    )
    spot_ticks = await gate.fetch_ticks(spot_symbol, tr)
    assert len(spot_ticks) == 1
    assert spot_ticks[0].amount == 25000.0


def test_ticks_helpers_unsupported_category_raise() -> None:
    bad_symbol = Symbol(Exchange.BYBIT, Category.OPTION, Ticker("BTC-OPT"))
    with pytest.raises(ValueError, match="Unsupported Bybit category"):
        _ticks_day_url(bad_symbol, Time.from_str("2026-01-01"))
    with pytest.raises(ValueError, match="Unsupported Bybit category"):
        _parse_day_ticks(Category.OPTION, "")
