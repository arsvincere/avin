# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging
from typing import Any

from avin.domain.account.position import Position
from avin.domain.command.order import AmendOrder, CancelOrder, PostOrder
from avin.domain.event.protocol import EventSink
from avin.domain.instrument.category import Category
from avin.domain.market.money import Money
from avin.domain.market.venue import Venue
from avin.domain.order.order import AnyOrder
from avin.gateway.bybit.error import BybitHttpError
from avin.gateway.bybit.mapper.facade import Mapper
from avin.gateway.bybit.transport.http import BybitHttp
from avin.gateway.bybit.transport.ws import BybitWs

log = logging.getLogger(__name__)


class BybitExec:
    def __init__(
        self,
        http: BybitHttp,
        ws: BybitWs,
        sink: EventSink,
    ) -> None:
        self._http = http
        self._ws = ws
        self._sink = sink
        self._subscribed = False

    @property
    def venue(self) -> Venue:
        return Venue.BYBIT

    async def start_stream(self) -> None:
        if self._subscribed:
            return

        await self._ws.subscribe_private(_PRIVATE_TOPICS)
        self._subscribed = True

    def reset_stream(self) -> None:
        self._subscribed = False

    async def post_order(self, cmd: PostOrder) -> None:
        await self.start_stream()
        payload = Mapper.to_bybit_post_payload(cmd)

        try:
            await self._http.post_order(payload)
        except BybitHttpError as exc:
            log.error(f"Failed to post order {cmd.order.id}: {exc}")
            raise

    async def amend_order(self, cmd: AmendOrder) -> None:
        await self.start_stream()
        payload = Mapper.to_bybit_amend_payload(cmd)

        try:
            await self._http.amend_order(payload)
        except BybitHttpError as exc:
            log.error(f"Failed to amend order {cmd.order.id}: {exc}")
            raise

    async def cancel_order(self, cmd: CancelOrder) -> None:
        await self.start_stream()
        payload = Mapper.to_bybit_cancel_payload(cmd)

        try:
            await self._http.cancel_order(payload)
        except BybitHttpError as exc:
            log.error(f"Failed to cancel order {cmd.order.id}: {exc}")
            raise

    async def fetch_balances(self) -> list[Money]:
        raw_accounts = await self._http.fetch_wallet_balance("UNIFIED")

        return Mapper.from_bybit_balances(raw_accounts)

    async def fetch_open_orders(self) -> list[AnyOrder]:
        orders: list[AnyOrder] = []
        for cat in (Category.PERPETUAL, Category.SPOT):
            bybit_cat = Mapper.to_bybit_category(cat)
            settle = "USDT" if cat is Category.PERPETUAL else None
            raw = await self._http.fetch_open_orders(
                category=bybit_cat,
                settle_coin=settle,
            )
            orders.extend(Mapper.from_bybit_open_orders(bybit_cat, raw))

        return orders

    async def fetch_positions(self) -> list[Position]:
        bybit_cat = Mapper.to_bybit_category(Category.PERPETUAL)
        raw = await self._http.fetch_positions(
            category=bybit_cat,
            settle_coin="USDT",
        )

        return Mapper.from_bybit_positions(bybit_cat, raw)

    def on_message(self, _tag: str, msg: dict[str, Any]) -> None:
        topic = str(msg.get("topic", ""))
        match topic:
            case "order":
                for event in Mapper.from_bybit_ws_orders(msg):
                    self._sink.send_event(event)
            case "execution":
                for event in Mapper.from_bybit_ws_fills(msg):
                    self._sink.send_event(event)
            case "position":
                for event in Mapper.from_bybit_ws_positions(msg):
                    self._sink.send_event(event)
            case _:
                pass


_PRIVATE_TOPICS = ("order", "execution", "position")
