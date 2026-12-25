# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence
from typing import cast

from avin.domain.command.stream import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.domain.data.provider import Provider
from avin.domain.event.dto import BarDto, TickDto
from avin.domain.order.venue import Venue
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.bybit.bak.bak.transport.ws import BybitWs
from avin.gateway.bybit.bak.gate.stream import BybitStream
from tests._factories.instrument import make_symbol
from tests._fixtures.gateway import FakeEventSink


class _StubStreamWs:
    def __init__(self) -> None:
        self.subscribed: list[tuple[str, list[str]]] = []
        self.unsubscribed: list[tuple[str, list[str]]] = []

    async def subscribe_public(
        self, category: str, topics: Sequence[str]
    ) -> None:
        self.subscribed.append((category, list(topics)))

    async def unsubscribe_public(
        self, category: str, topics: Sequence[str]
    ) -> None:
        self.unsubscribed.append((category, list(topics)))


def _make_stream() -> tuple[BybitStream, _StubStreamWs, FakeEventSink]:
    ws = _StubStreamWs()
    sink = FakeEventSink()
    stream = BybitStream(cast(BybitWs, ws), sink)
    return stream, ws, sink


async def test_sub_and_unsub_bars_and_ticks_grouped_by_category() -> None:
    stream, ws, _ = _make_stream()
    assert stream.venue is Venue.BYBIT
    assert stream.provider is Provider.BYBIT

    perp_btc = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    spot_eth = make_symbol("BYBIT.SPOT.ETHUSDT")

    await stream.sub_bars(
        [
            SubBars(symbol=perp_btc, tf=TimeFrame.H1),
            SubBars(symbol=spot_eth, tf=TimeFrame.M5),
        ]
    )
    assert ws.subscribed == [
        ("linear", ["kline.60.BTCUSDT"]),
        ("spot", ["kline.5.ETHUSDT"]),
    ]

    await stream.unsub_bars(
        [
            UnsubBars(symbol=perp_btc, tf=TimeFrame.H1),
            UnsubBars(symbol=spot_eth, tf=TimeFrame.M5),
        ]
    )
    assert ws.unsubscribed == [
        ("linear", ["kline.60.BTCUSDT"]),
        ("spot", ["kline.5.ETHUSDT"]),
    ]

    ws.subscribed.clear()
    ws.unsubscribed.clear()

    await stream.sub_ticks([SubTicks(symbol=perp_btc), SubTicks(symbol=spot_eth)])
    assert ws.subscribed == [
        ("linear", ["publicTrade.BTCUSDT"]),
        ("spot", ["publicTrade.ETHUSDT"]),
    ]

    await stream.unsub_ticks(
        [UnsubTicks(symbol=perp_btc), UnsubTicks(symbol=spot_eth)]
    )
    assert ws.unsubscribed == [
        ("linear", ["publicTrade.BTCUSDT"]),
        ("spot", ["publicTrade.ETHUSDT"]),
    ]


def test_on_message_routes_kline_and_public_trade() -> None:
    stream, _, sink = _make_stream()

    stream.on_message(
        "linear",
        {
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
                    "confirm": True,
                    "timestamp": 1700000000050,
                }
            ],
        },
    )

    stream.on_message(
        "spot",
        {
            "topic": "publicTrade.ETHUSDT",
            "type": "snapshot",
            "ts": 1700000000100,
            "data": [
                {
                    "T": 1700000000050,
                    "s": "ETHUSDT",
                    "S": "Buy",
                    "v": "1.0",
                    "p": "3000.0",
                }
            ],
        },
    )

    # Неизвестный топик безопасно игнорируется
    stream.on_message("linear", {"topic": "orderbook.1.BTCUSDT", "data": {}})

    assert len(sink.events) == 2
    assert isinstance(sink.events[0], BarDto)
    assert isinstance(sink.events[1], TickDto)
