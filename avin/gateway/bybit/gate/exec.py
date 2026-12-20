# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import logging
from typing import Any

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.event.account import BalanceUpdated
from avin.domain.event.order import (
    FillEvent,
    OrderAmended,
    OrderCanceled,
    OrderPosted,
    OrderRejected,
    OrderTriggered,
)
from avin.domain.event.protocol import EventSink
from avin.domain.market.money import Money
from avin.domain.market.venue import Venue
from avin.domain.order.fill import Fill
from avin.domain.order.limit import LimitOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.time.time_range import TimeRange
from avin.gateway.bybit.error import BybitHttpError
from avin.gateway.bybit.mapper.facade import Mapper
from avin.gateway.bybit.transport.http import BybitHttp
from avin.gateway.bybit.transport.ws import BybitWs
from avin.gateway.registry import GateRegistry

log = logging.getLogger(__name__)

_PRIVATE_TOPICS = ("order", "execution", "position", "wallet")

NEW = OrderStatus.NEW
SUBMITTED = OrderStatus.SUBMITTED
POSTED = OrderStatus.POSTED
TRIGGERED = OrderStatus.TRIGGERED
PARTIAL = OrderStatus.PARTIAL
FILLED = OrderStatus.FILLED
CANCELED = OrderStatus.CANCELED
REJECTED = OrderStatus.REJECTED


class BybitExec:
    def __init__(
        self,
        http: BybitHttp,
        ws: BybitWs,
        registry: GateRegistry,
        sink: EventSink,
    ) -> None:
        self._http = http
        self._ws = ws
        self._registry = registry
        self._sink = sink

    @property
    def venue(self) -> Venue:
        return Venue.BYBIT

    async def start_stream(self) -> None:
        await self._ws.subscribe_private(_PRIVATE_TOPICS)

    # ── Current state ───────────────────────────────────────────────────────

    async def fetch_accounts(self) -> list[Account]:
        # TODO: спотовые активы они у бабита приходят как балансы и пока
        # скипаются в Mapper.from_bybit_http_balances позже их нужно
        # маппить в Position(Category.SPOT)

        today = TimeRange.today()
        from_ms = Mapper.to_bybit_time(today.begin)
        till_ms = Mapper.to_bybit_time(today.end) - 1

        api_info, raw_balances, raw_linear_positions = await asyncio.gather(
            self._http.fetch_raw_account_info(),
            self._http.fetch_raw_balances("UNIFIED"),
            self._http.fetch_raw_positions("linear", settle_coin="USDT"),
        )

        (
            raw_spot_orders,
            raw_linear_orders,
            raw_spot_fills,
            raw_linear_fills,
        ) = await asyncio.gather(
            self._http.fetch_raw_open_orders("spot"),
            self._http.fetch_raw_open_orders("linear"),
            self._http.fetch_raw_fill_history("spot", from_ms, till_ms),
            self._http.fetch_raw_fill_history("linear", from_ms, till_ms),
        )

        account_ext_id = str(api_info["userID"]).strip()
        if not account_ext_id:
            raise ValueError("Bybit query-api returned empty userID")

        # тут проверка чтобы не затирать имеющийся аккаунт Id при
        # повторных запросах fetch_accounts, а при первом запросе создаем Id
        if account_ext_id in self._registry.account_ext_ids:
            account_id = self._registry.account_id(account_ext_id)
        else:
            account_id = Id.new()

        balances = Mapper.from_bybit_http_balances(raw_balances)
        spot_orders = Mapper.from_bybit_http_orders(
            account_id, "spot", raw_spot_orders, raw_spot_fills
        )
        linear_orders = Mapper.from_bybit_http_orders(
            account_id, "linear", raw_linear_orders, raw_linear_fills
        )
        positions = Mapper.from_bybit_http_positions(
            account_id, "linear", raw_linear_positions
        )

        orders = [*spot_orders, *linear_orders]
        account = Account(
            id=account_id,
            venue=Venue.BYBIT,
            name="Unified",
            ext_id=account_ext_id,
            balances=tuple(balances),
            orders=tuple(orders),
            positions=tuple(positions),
        )

        self._registry.register_accounts([account])
        for order in orders:
            self._registry.register_order(order)

        return [account]

    async def fetch_balances(self, account_id: Id) -> list[Money]:
        self._registry.validate_account(account_id)
        raw_balances = await self._http.fetch_raw_balances("UNIFIED")
        return Mapper.from_bybit_http_balances(raw_balances)

    async def fetch_orders(self, account_id: Id) -> list[AnyOrder]:
        self._registry.validate_account(account_id)
        today = TimeRange.today()
        from_ms = Mapper.to_bybit_time(today.begin)
        till_ms = Mapper.to_bybit_time(today.end) - 1

        (
            raw_spot_orders,
            raw_linear_orders,
            raw_spot_fills,
            raw_linear_fills,
        ) = await asyncio.gather(
            self._http.fetch_raw_open_orders("spot"),
            self._http.fetch_raw_open_orders("linear"),
            self._http.fetch_raw_fill_history("spot", from_ms, till_ms),
            self._http.fetch_raw_fill_history("linear", from_ms, till_ms),
        )
        spot_orders = Mapper.from_bybit_http_orders(
            account_id, "spot", raw_spot_orders, raw_spot_fills
        )
        linear_orders = Mapper.from_bybit_http_orders(
            account_id, "linear", raw_linear_orders, raw_linear_fills
        )

        orders = [*spot_orders, *linear_orders]
        for order in orders:
            self._registry.register_order(order)

        return orders

    async def fetch_positions(self, account_id: Id) -> list[Position]:
        self._registry.validate_account(account_id)
        raw_positions = await self._http.fetch_raw_positions(
            "linear", settle_coin="USDT"
        )
        return Mapper.from_bybit_http_positions(
            account_id, "linear", raw_positions
        )

    # ── Execution ───────────────────────────────────────────────────────────

    async def post_order(self, order: AnyOrder) -> None:
        self._registry.validate_account(order.account_id)
        self._registry.register_order(order)

        payload = Mapper.to_bybit_post_payload(order)
        try:
            await self._http.post_order(payload)
        # TODO: привести Bybit*Error к единому GatewayError доменному
        # и продумать поведение движка на различные ошибки
        except BybitHttpError as exc:
            # Коды Bybit API >= 10000 (кроме 10006 rate limit) означают
            # бизнес-отказ биржи. Транспортные/HTTP ошибки пробрасываем
            # наверх, так как ордер мог успеть встать в стакан.
            if exc.code < 10000 or exc.code == 10006:
                raise

            # code > 10000 - ордер отклонен
            rejected = (
                order.reject()
                if order.status.can_set(OrderStatus.REJECTED)
                else order
            )
            self._registry.register_order(rejected)
            self._sink.send_event(OrderRejected(rejected, exc.message))

    async def amend_order(self, order: AnyOrder) -> None:
        # TODO: переводить BybitHttpError в доменный GatewayOrderError

        self._registry.validate_account(order.account_id)
        payload = Mapper.to_bybit_amend_payload(order)
        await self._http.amend_order(payload)

    async def cancel_order(self, order: AnyOrder) -> None:
        # TODO: переводить BybitHttpError в доменный GatewayOrderError

        self._registry.validate_account(order.account_id)
        payload = Mapper.to_bybit_cancel_payload(order)
        await self._http.cancel_order(payload)

    # ── History ─────────────────────────────────────────────────────────────

    async def fetch_orders_for(
        self,
        account_id: Id,
        time_range: TimeRange,
    ) -> list[AnyOrder]:
        # TODO: Bybit API limits range to 7 days

        self._registry.validate_account(account_id)
        if time_range.is_empty:
            raise ValueError("Cannot fetch orders for empty time range")

        from_ms = Mapper.to_bybit_time(time_range.begin)
        till_ms = Mapper.to_bybit_time(time_range.end) - 1

        (
            raw_spot_orders,
            raw_linear_orders,
            raw_spot_fills,
            raw_linear_fills,
        ) = await asyncio.gather(
            self._http.fetch_raw_order_history("spot", from_ms, till_ms),
            self._http.fetch_raw_order_history("linear", from_ms, till_ms),
            self._http.fetch_raw_fill_history("spot", from_ms, till_ms),
            self._http.fetch_raw_fill_history("linear", from_ms, till_ms),
        )
        spot_orders = Mapper.from_bybit_http_orders(
            account_id, "spot", raw_spot_orders, raw_spot_fills
        )
        linear_orders = Mapper.from_bybit_http_orders(
            account_id, "linear", raw_linear_orders, raw_linear_fills
        )

        orders = [*spot_orders, *linear_orders]
        for order in orders:
            self._registry.register_order(order)

        return orders

    async def fetch_fills_for(
        self,
        account_id: Id,
        time_range: TimeRange,
        filter_order_id: Id | None = None,
    ) -> list[Fill]:
        # TODO: Bybit API limits range to 7 days

        self._registry.validate_account(account_id)
        if time_range.is_empty:
            raise ValueError("Cannot fetch fills for empty time range")

        from_ms = Mapper.to_bybit_time(time_range.begin)
        till_ms = Mapper.to_bybit_time(time_range.end) - 1
        link_id = (
            str(filter_order_id) if filter_order_id is not None else None
        )

        raw_spot, raw_linear = await asyncio.gather(
            self._http.fetch_raw_fill_history(
                "spot", from_ms, till_ms, link_id
            ),
            self._http.fetch_raw_fill_history(
                "linear", from_ms, till_ms, link_id
            ),
        )
        spot_fills = Mapper.from_bybit_http_fills(
            account_id, "spot", raw_spot
        )
        linear_fills = Mapper.from_bybit_http_fills(
            account_id, "linear", raw_linear
        )

        return [*spot_fills, *linear_fills]

    # ── Stream Handlers ─────────────────────────────────────────────────────

    def on_message(self, tag: str, msg: dict[str, Any]) -> None:
        account_ids = self._registry.account_ids
        if not account_ids:
            log.warning(
                f"BybitExec received WS '{tag}' before accounts registered"
            )
            return

        account_id = account_ids[0]
        match tag:
            case "execution":
                self._on_fill(account_id, msg)
            case "order":
                self._on_order(account_id, msg)
            case "position":
                self._on_position(account_id, msg)
            case "wallet":
                self._on_wallet(account_id, msg)
            case _:
                log.debug(f"Unhandled Bybit private topic: {tag}")

    def _on_fill(self, account_id: Id, msg: dict[str, Any]) -> None:
        fills = Mapper.from_bybit_ws_fills(account_id, msg)
        for fill in fills:
            local = self._registry.order(fill.order_id)
            assert local is not None, f"unknown order id={fill.order_id}"

            # Защита от дублей и гонок первой синхронизации: фил мог уже
            # прийти по HTTP в fetch_accounts/fetch_orders, а затем доехать
            # по WebSocket
            if any(f.ext_id == fill.ext_id for f in local.fills):
                continue

            if local.is_open:
                updated = local.apply_fill(fill)
                self._registry.register_order(updated)

            self._sink.send_event(FillEvent(fill))

    def _on_order(self, account_id: Id, msg: dict[str, Any]) -> None:
        incoming_orders = Mapper.from_bybit_ws_orders(account_id, msg)
        for incoming in incoming_orders:
            local = self._registry.order(incoming.id)
            assert local is not None, f"unknown order id={incoming.id}"

            match incoming.status:
                case OrderStatus.POSTED:
                    if local.status in (NEW, SUBMITTED):
                        assert incoming.ext_id is not None
                        posted = local.post(incoming.ext_id)
                        self._registry.register_order(posted)
                        self._sink.send_event(OrderPosted(posted))
                        continue

                    # Защита от дублей WS (повторный POSTED без изменений)
                    amended = self._amend_order(local, incoming)
                    if amended is not None:
                        self._registry.register_order(amended)
                        self._sink.send_event(OrderAmended(amended))

                case OrderStatus.TRIGGERED:
                    assert isinstance(local, (StopOrder, StopLimitOrder))
                    triggered = local.trigger()
                    self._registry.register_order(triggered)
                    self._sink.send_event(OrderTriggered(triggered))

                case OrderStatus.CANCELED:
                    # Защита от дублей WS (повторное сообщение об отмене)
                    if local.status is OrderStatus.CANCELED:
                        continue
                    canceled = local.cancel()
                    self._registry.register_order(canceled)
                    self._sink.send_event(OrderCanceled(canceled, None))

                case OrderStatus.REJECTED:
                    # Защита от гонки: post_order мог уже перевести ордер
                    # в REJECTED по HTTP-ошибке, а следом приехал WS-дубль
                    if local.status is OrderStatus.REJECTED:
                        continue
                    rejected = local.reject()
                    self._registry.register_order(rejected)
                    self._sink.send_event(
                        OrderRejected(rejected, "Rejected by Bybit")
                    )

                case _:
                    raise AssertionError(f"Unreachable: {incoming.status}")

    def _on_position(self, account_id: Id, msg: dict[str, Any]) -> None:
        events = Mapper.from_bybit_ws_positions(account_id, msg)
        for event in events:
            self._sink.send_event(event)

    def _on_wallet(self, account_id: Id, msg: dict[str, Any]) -> None:
        balances = Mapper.from_bybit_ws_balances(msg)
        for balance in balances:
            self._sink.send_event(BalanceUpdated(account_id, balance))

    def _amend_order(
        self,
        local: AnyOrder,
        incoming: AnyOrder,
    ) -> AnyOrder | None:
        qty_arg = incoming.qty if incoming.qty != local.qty else None

        match (local, incoming):
            case (LimitOrder(), LimitOrder()):
                price_arg = (
                    incoming.price if incoming.price != local.price else None
                )
                if qty_arg is None and price_arg is None:
                    return None

                return local.amend(qty=qty_arg, price=price_arg)

            case (StopOrder(), StopOrder()):
                stop_arg = (
                    incoming.stop_price
                    if incoming.stop_price != local.stop_price
                    else None
                )
                if qty_arg is None and stop_arg is None:
                    return None

                return local.amend(qty=qty_arg, stop_price=stop_arg)

            case (StopLimitOrder(), StopLimitOrder()):
                stop_arg = (
                    incoming.stop_price
                    if incoming.stop_price != local.stop_price
                    else None
                )
                exec_arg = (
                    incoming.exec_price
                    if incoming.exec_price != local.exec_price
                    else None
                )
                if qty_arg is None and stop_arg is None and exec_arg is None:
                    return None

                return local.amend(
                    qty=qty_arg,
                    stop_price=stop_arg,
                    exec_price=exec_arg,
                )

            case _:
                raise AssertionError(
                    f"Unreachable: amend mismatch {local} vs {incoming}"
                )
