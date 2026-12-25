# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.chart.bar import Bar
from avin.domain.command.stream import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.domain.footprint.tick import Tick
from avin.domain.market.side import Side
from avin.domain.time.time import MILLI, SECOND, Time
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.bybit.bak.mapper.market import MarketMapper
from tests._factories.instrument import make_symbol


def test_side_roundtrip_and_error() -> None:
    assert MarketMapper.to_bybit_side(Side.BUY) == "Buy"
    assert MarketMapper.to_bybit_side(Side.SELL) == "Sell"
    assert MarketMapper.from_bybit_side("Buy") is Side.BUY
    assert MarketMapper.from_bybit_side("Sell") is Side.SELL

    with pytest.raises(ValueError, match="Unknown Bybit side"):
        MarketMapper.from_bybit_side("Hold")


def test_topics_formatting() -> None:
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    assert (
        MarketMapper.to_bybit_bar_topic(SubBars(symbol=symbol, tf=TimeFrame.H1))
        == "kline.60.BTCUSDT"
    )
    assert (
        MarketMapper.to_bybit_bar_topic(UnsubBars(symbol=symbol, tf=TimeFrame.M5))
        == "kline.5.BTCUSDT"
    )
    assert (
        MarketMapper.to_bybit_tick_topic(SubTicks(symbol=symbol))
        == "publicTrade.BTCUSDT"
    )
    assert (
        MarketMapper.to_bybit_tick_topic(UnsubTicks(symbol=symbol))
        == "publicTrade.BTCUSDT"
    )


def test_from_bybit_bars_reverses_order() -> None:
    # Bybit возвращает бары от новых к старым
    raw = [
        ["1700003600000", "105", "110", "104", "108", "20", "2100"],
        ["1700000000000", "100", "106", "99", "105", "10", "1020"],
    ]
    bars = MarketMapper.from_bybit_bars(raw)
    assert bars == [
        Bar(Time(1_700_000_000 * SECOND), 100.0, 106.0, 99.0, 105.0, 10.0),
        Bar(Time(1_700_003_600 * SECOND), 105.0, 110.0, 104.0, 108.0, 20.0),
    ]


def test_from_bybit_perp_ticks_valid_and_errors() -> None:
    csv_text = (
        "timestamp,symbol,side,size,price,tickDirection,"
        "trdMatchID,grossValue,homeNotional,foreignNotional,RPI\n"
        "1700000000.5,BTCUSDT,Buy,0.25,50000.0,PlusTick,id1,0,0.25,12500.0,0\n"
        "\n"
        "1700000001.0,BTCUSDT,Sell,0.50,49990.0,MinusTick,id2,0,0.50,24995.0,0\n"
    )
    ticks = MarketMapper.from_bybit_perp_ticks(csv_text)
    assert ticks == [
        Tick(
            time=Time(int(1700000000.5 * SECOND)),
            side=Side.BUY,
            price=50000.0,
            qty=0.25,
            amount=12500.0,
        ),
        Tick(
            time=Time(1700000001 * SECOND),
            side=Side.SELL,
            price=49990.0,
            qty=0.50,
            amount=24995.0,
        ),
    ]

    with pytest.raises(ValueError, match="Empty Bybit perpetual ticks CSV"):
        MarketMapper.from_bybit_perp_ticks("")

    with pytest.raises(
        ValueError, match="Unexpected Bybit perpetual CSV header"
    ):
        MarketMapper.from_bybit_perp_ticks("bad,header,cols\n1,2,3\n")


def test_from_bybit_spot_ticks_valid_and_errors() -> None:
    csv_text = (
        "id,timestamp,price,volume,side,rpi\n"
        "1,1700000000500,50000.0,0.2,Buy,0\n"
        "\n"
        "2,1700000001000,49900.0,0.5,Sell,0\n"
    )
    ticks = MarketMapper.from_bybit_spot_ticks(csv_text)
    assert ticks == [
        Tick(
            time=Time(1_700_000_000_500 * MILLI),
            side=Side.BUY,
            price=50000.0,
            qty=0.2,
            amount=10000.0,
        ),
        Tick(
            time=Time(1_700_000_001_000 * MILLI),
            side=Side.SELL,
            price=49900.0,
            qty=0.5,
            amount=24950.0,
        ),
    ]

    with pytest.raises(ValueError, match="Empty Bybit spot ticks CSV"):
        MarketMapper.from_bybit_spot_ticks("")

    with pytest.raises(ValueError, match="Unexpected Bybit spot CSV header"):
        MarketMapper.from_bybit_spot_ticks("id,ts,p,v,s\n1,2,3,4,Buy\n")


def test_from_bybit_ws_bars_and_ticks() -> None:
    bar_msg = {
        "topic": "kline.60.BTCUSDT",
        "type": "snapshot",
        "ts": 1700000000100,
        "data": [
            {
                "start": 1700000000000,
                "end": 1700003599999,
                "interval": "60",
                "open": "50000",
                "close": "50500",
                "high": "50600",
                "low": "49900",
                "volume": "12.5",
                "turnover": "625000",
                "confirm": False,
                "timestamp": 1700000000050,
            }
        ],
    }
    bar_events = MarketMapper.from_bybit_ws_bars("linear", bar_msg)
    assert len(bar_events) == 1
    assert bar_events[0].symbol == make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    assert bar_events[0].tf is TimeFrame.H1
    assert bar_events[0].bar.c == 50500.0

    with pytest.raises(ValueError, match="Unexpected Bybit kline topic"):
        MarketMapper.from_bybit_ws_bars(
            "linear", {**bar_msg, "topic": "bad.topic"}
        )

    tick_msg = {
        "topic": "publicTrade.ETHUSDT",
        "type": "snapshot",
        "ts": 1700000000100,
        "data": [
            {
                "T": 1700000000050,
                "s": "ETHUSDT",
                "S": "Sell",
                "v": "2.0",
                "p": "3000.0",
            }
        ],
    }
    tick_events = MarketMapper.from_bybit_ws_ticks("spot", tick_msg)
    assert len(tick_events) == 1
    assert tick_events[0].symbol == make_symbol("BYBIT.SPOT.ETHUSDT")
    assert tick_events[0].tick.side is Side.SELL
    assert tick_events[0].tick.amount == 6000.0

    with pytest.raises(ValueError, match="Unexpected Bybit trade topic"):
        MarketMapper.from_bybit_ws_ticks(
            "spot", {**tick_msg, "topic": "bad.topic"}
        )
