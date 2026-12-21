# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections import defaultdict
from collections.abc import Sequence

import msgspec

from avin.domain.command.stream import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.domain.event.protocol import EventSink
from avin.gateway.bybit.inbound.bar import BybitWsBarMsg
from avin.gateway.bybit.inbound.tick import BybitWsTickMsg
from avin.gateway.bybit.outbound._mapper import OutMapper
from avin.gateway.bybit.outbound.subscription import BybitSubscriptionRequest
from avin.gateway.bybit.transport.ws import BybitWs

_BAR_DECODER = msgspec.json.Decoder(BybitWsBarMsg)
_TICK_DECODER = msgspec.json.Decoder(BybitWsTickMsg)


class BybitStream:
    def __init__(self, ws: BybitWs, sink: EventSink) -> None:
        self._ws = ws
        self._sink = sink

    async def sub_bars(self, subscriptions: Sequence[SubBars]) -> None:
        grouped: dict[str, list[str]] = defaultdict(list)
        for sub in subscriptions:
            category = OutMapper.category(sub.iid.category)
            topic = BybitSubscriptionRequest.bar(sub)
            grouped[category].append(topic)

        for category, topics in grouped.items():
            await self._ws.subscribe_public(category, topics)

    async def unsub_bars(self, subscriptions: Sequence[UnsubBars]) -> None:
        grouped: dict[str, list[str]] = defaultdict(list)
        for sub in subscriptions:
            category = OutMapper.category(sub.iid.category)
            topic = BybitSubscriptionRequest.bar(sub)
            grouped[category].append(topic)

        for category, topics in grouped.items():
            await self._ws.unsubscribe_public(category, topics)

    async def sub_ticks(self, subscriptions: Sequence[SubTicks]) -> None:
        grouped: dict[str, list[str]] = defaultdict(list)
        for sub in subscriptions:
            category = OutMapper.category(sub.iid.category)
            topic = BybitSubscriptionRequest.tick(sub)
            grouped[category].append(topic)

        for category, topics in grouped.items():
            await self._ws.subscribe_public(category, topics)

    async def unsub_ticks(self, subscriptions: Sequence[UnsubTicks]) -> None:
        grouped: dict[str, list[str]] = defaultdict(list)
        for sub in subscriptions:
            category = OutMapper.category(sub.iid.category)
            topic = BybitSubscriptionRequest.tick(sub)
            grouped[category].append(topic)

        for category, topics in grouped.items():
            await self._ws.unsubscribe_public(category, topics)

    def on_message(
        self,
        category: str,
        topic: str,
        raw: str | bytes,
    ) -> None:
        if topic.startswith("kline."):
            msg = _BAR_DECODER.decode(raw)
            for event in msg.to_bar_events(category):
                self._sink.send_event(event)
        elif topic.startswith("publicTrade."):
            msg = _TICK_DECODER.decode(raw)
            for event in msg.to_tick_events(category):
                self._sink.send_event(event)
