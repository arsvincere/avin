# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections import defaultdict
from collections.abc import Sequence

from avin.domain.command.port import (
    SubBars,
    SubTicks,
    UnsubBars,
    UnsubTicks,
)
from avin.transport.bybit.outbound._mapper import OutMapper
from avin.transport.bybit.outbound.subscription import (
    BybitSubscriptionRequest,
)
from avin.transport.bybit.wire.ws import BybitWs


class BybitStream:
    def __init__(self, ws: BybitWs) -> None:
        self._ws = ws

    async def sub_execution(self) -> None:
        await self._ws.subscribe_private(_PRIVATE_TOPICS)

    async def unsub_execution(self) -> None:
        await self._ws.unsubscribe_private(_PRIVATE_TOPICS)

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


_PRIVATE_TOPICS = ("order", "execution", "position", "wallet")
