# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from typing import Any

from avin.domain.command.stream import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.domain.data.provider import Provider
from avin.domain.event.protocol import EventSink
from avin.domain.market.venue import Venue
from avin.gateway.bybit.mapper.facade import Mapper
from avin.gateway.bybit.transport.ws import BybitWs


class BybitStream:
    def __init__(self, ws: BybitWs, sink: EventSink) -> None:
        self._ws = ws
        self._sink = sink

    @property
    def venue(self) -> Venue:
        return Venue.BYBIT

    @property
    def provider(self) -> Provider:
        return Provider.BYBIT

    async def sub_bars(self, subscriptions: Sequence[SubBars]) -> None:
        grouped: dict[str, list[str]] = defaultdict(list)
        for sub in subscriptions:
            category = Mapper.to_bybit_category(sub.iid.category)
            topic = Mapper.to_bybit_bar_topic(sub)
            grouped[category].append(topic)

        for category, topics in grouped.items():
            await self._ws.subscribe_public(category, topics)

    async def unsub_bars(self, subscriptions: Sequence[UnsubBars]) -> None:
        grouped: dict[str, list[str]] = defaultdict(list)
        for sub in subscriptions:
            category = Mapper.to_bybit_category(sub.iid.category)
            topic = Mapper.to_bybit_bar_topic(sub)
            grouped[category].append(topic)

        for category, topics in grouped.items():
            await self._ws.unsubscribe_public(category, topics)

    async def sub_ticks(self, subscriptions: Sequence[SubTicks]) -> None:
        grouped: dict[str, list[str]] = defaultdict(list)
        for sub in subscriptions:
            category = Mapper.to_bybit_category(sub.iid.category)
            topic = Mapper.to_bybit_tick_topic(sub)
            grouped[category].append(topic)

        for category, topics in grouped.items():
            await self._ws.subscribe_public(category, topics)

    async def unsub_ticks(self, subscriptions: Sequence[UnsubTicks]) -> None:
        grouped: dict[str, list[str]] = defaultdict(list)
        for sub in subscriptions:
            category = Mapper.to_bybit_category(sub.iid.category)
            topic = Mapper.to_bybit_tick_topic(sub)
            grouped[category].append(topic)

        for category, topics in grouped.items():
            await self._ws.unsubscribe_public(category, topics)

    def on_message(self, category: str, msg: dict[str, Any]) -> None:
        topic = str(msg.get("topic", ""))
        if topic.startswith("kline."):
            for event in Mapper.from_bybit_ws_bars(category, msg):
                self._sink.send_event(event)
        elif topic.startswith("publicTrade."):
            for event in Mapper.from_bybit_ws_ticks(category, msg):
                self._sink.send_event(event)
