# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import logging

import msgspec

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.event.order import (
    OrderAmended,
    OrderCanceled,
    OrderPosted,
    OrderRejected,
    OrderTriggered,
)
from avin.domain.event.protocol import EventSink
from avin.domain.market.money import Money
from avin.domain.order.fill import Fill
from avin.domain.order.limit import LimitOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.time.time_range import TimeRange
from avin.gateway.bybit.error import BybitHttpError
from avin.gateway.bybit.inbound.balance import BybitWsBalanceMsg
from avin.gateway.bybit.inbound.fill import BybitWsFillMsg
from avin.gateway.bybit.inbound.order import (
    BybitOrderDto,
    BybitWsOrderMsg,
)
from avin.gateway.bybit.inbound.position import BybitWsPositionMsg
from avin.gateway.bybit.outbound._mapper import OutMapper
from avin.gateway.bybit.outbound.order import BybitOrderRequest
from avin.gateway.bybit.transport.http import BybitHttp
from avin.gateway.bybit.transport.ws import BybitWs
from avin.gateway.registry import GateRegistry

log = logging.getLogger(__name__)

_PRIVATE_TOPICS = ("order", "execution", "position", "wallet")
_ORDER_DECODER = msgspec.json.Decoder(BybitWsOrderMsg)
_FILL_DECODER = msgspec.json.Decoder(BybitWsFillMsg)
_POSITION_DECODER = msgspec.json.Decoder(BybitWsPositionMsg)
_BALANCE_DECODER = msgspec.json.Decoder(BybitWsBalanceMsg)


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

    async def start_stream(self) -> None:
        await self._ws.subscribe_private(_PRIVATE_TOPICS)

    # ── Current state ───────────────────────────────────────────────────────

    async def fetch_accounts(self) -> list[Account]:
        # TODO: спотовые активы они у бабита приходят как балансы и пока
        # скипаются в BybitBalanceItem.to_money позже их нужно
        # маппить в Position(Category.SPOT)

        today = TimeRange.today()
        from_ms = OutMapper.time(today.begin)
        till_ms = OutMapper.time(today.end) - 1

        account_resp, balances_resp, positions_resp = await asyncio.gather(
            self._http.fetch_account_info(),
            self._http.fetch_balances("UNIFIED"),
            self._http.fetch_positions("linear", settle_coin="USDT"),
        )

        (
            spot_orders_resp,
            linear_orders_resp,
            spot_fills_resp,
            linear_fills_resp,
        ) = await asyncio.gather(
            self._http.fetch_open_orders("spot"),
            self._http.fetch_open_orders("linear"),
            self._http.fetch_fill_history("spot", from_ms, till_ms),
            self._http.fetch_fill_history("linear", from_ms, till_ms),
        )

        ext_id = str(account_resp.user_id).strip()
        if not ext_id or account_resp.user_id <= 0:
            raise ValueError("Bybit query-api returned invalid userID")

        # тут проверка чтобы не затирать имеющийся аккаунт Id при
        # повторных запросах fetch_accounts, а при первом запросе создаем Id
        if ext_id in self._registry.account_ext_ids:
            account_id = self._registry.account_id(ext_id)
        else:
            account_id = Id.new()

        balances = balances_resp.to_balances()
        spot_fills = spot_fills_resp.to_fills(account_id)
        linear_fills = linear_fills_resp.to_fills(account_id)
        spot_orders = [
            dto.to_order(spot_fills)
            for dto in spot_orders_resp.to_dtos(account_id)
        ]
        linear_orders = [
            dto.to_order(linear_fills)
            for dto in linear_orders_resp.to_dtos(account_id)
        ]
        positions = positions_resp.to_positions(account_id)

        orders = [*spot_orders, *linear_orders]
        account = account_resp.to_account(
            account_id=account_id,
            balances=balances,
            orders=orders,
            positions=positions,
        )

        self._registry.register_accounts([account])
        for order in orders:
            self._registry.register_order(order)

        return [account]

    async def fetch_balances(self, account_id: Id) -> list[Money]:
        self._registry.validate_account(account_id)
        resp = await self._http.fetch_balances("UNIFIED")
        return resp.to_balances()

    async def fetch_orders(self, account_id: Id) -> list[AnyOrder]:
        self._registry.validate_account(account_id)
        today = TimeRange.today()
        from_ms = OutMapper.time(today.begin)
        till_ms = OutMapper.time(today.end) - 1

        (
            spot_orders_resp,
            linear_orders_resp,
            spot_fills_resp,
            linear_fills_resp,
        ) = await asyncio.gather(
            self._http.fetch_open_orders("spot"),
            self._http.fetch_open_orders("linear"),
            self._http.fetch_fill_history("spot", from_ms, till_ms),
            self._http.fetch_fill_history("linear", from_ms, till_ms),
        )
        spot_fills = spot_fills_resp.to_fills(account_id)
        linear_fills = linear_fills_resp.to_fills(account_id)
        spot_orders = [
            dto.to_order(spot_fills)
            for dto in spot_orders_resp.to_dtos(account_id)
        ]
        linear_orders = [
            dto.to_order(linear_fills)
            for dto in linear_orders_resp.to_dtos(account_id)
        ]

        orders = [*spot_orders, *linear_orders]
        for order in orders:
            self._registry.register_order(order)

        return orders

    async def fetch_positions(self, account_id: Id) -> list[Position]:
        self._registry.validate_account(account_id)
        resp = await self._http.fetch_positions("linear", settle_coin="USDT")
        return resp.to_positions(account_id)

    # ── Execution ───────────────────────────────────────────────────────────

    async def post_order(self, order: AnyOrder) -> None:
        self._registry.validate_account(order.account_id)
        self._registry.register_order(order)

        payload = BybitOrderRequest.post_request(order)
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
        payload = BybitOrderRequest.amend_request(order)
        await self._http.amend_order(payload)

    async def cancel_order(self, order: AnyOrder) -> None:
        # TODO: переводить BybitHttpError в доменный GatewayOrderError

        self._registry.validate_account(order.account_id)
        payload = BybitOrderRequest.cancel_request(order)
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

        from_ms = OutMapper.time(time_range.begin)
        till_ms = OutMapper.time(time_range.end) - 1

        (
            spot_orders_resp,
            linear_orders_resp,
            spot_fills_resp,
            linear_fills_resp,
        ) = await asyncio.gather(
            self._http.fetch_order_history("spot", from_ms, till_ms),
            self._http.fetch_order_history("linear", from_ms, till_ms),
            self._http.fetch_fill_history("spot", from_ms, till_ms),
            self._http.fetch_fill_history("linear", from_ms, till_ms),
        )
        spot_fills = spot_fills_resp.to_fills(account_id)
        linear_fills = linear_fills_resp.to_fills(account_id)
        spot_orders = [
            dto.to_order(spot_fills)
            for dto in spot_orders_resp.to_dtos(account_id)
        ]
        linear_orders = [
            dto.to_order(linear_fills)
            for dto in linear_orders_resp.to_dtos(account_id)
        ]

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

        from_ms = OutMapper.time(time_range.begin)
        till_ms = OutMapper.time(time_range.end) - 1
        link_id = (
            str(filter_order_id) if filter_order_id is not None else None
        )

        spot_resp, linear_resp = await asyncio.gather(
            self._http.fetch_fill_history("spot", from_ms, till_ms, link_id),
            self._http.fetch_fill_history(
                "linear", from_ms, till_ms, link_id
            ),
        )
        spot_fills = spot_resp.to_fills(account_id)
        linear_fills = linear_resp.to_fills(account_id)

        return [*spot_fills, *linear_fills]

    # ── Stream Handlers ─────────────────────────────────────────────────────

    def on_message(
        self,
        tag: str,
        topic: str,
        raw: str | bytes,
    ) -> None:
        account_ids = self._registry.account_ids
        if not account_ids:
            log.warning(
                f"BybitExec received WS '{topic}' before accounts registered"
            )
            return

        account_id = account_ids[0]
        match topic:
            case "execution":
                self._on_fill(account_id, raw)
            case "order":
                self._on_order(account_id, raw)
            case "position":
                self._on_position(account_id, raw)
            case "wallet":
                self._on_wallet(account_id, raw)
            case _:
                log.debug(f"Unhandled Bybit private topic: {topic}")

    def _on_fill(self, account_id: Id, raw: str | bytes) -> None:
        msg = _FILL_DECODER.decode(raw)
        for event in msg.to_fill_events(account_id):
            fill = event.fill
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

            self._sink.send_event(event)

    def _on_order(self, account_id: Id, raw: str | bytes) -> None:
        msg = _ORDER_DECODER.decode(raw)
        for incoming in msg.to_dtos(account_id):
            local = self._registry.order(incoming.id)
            assert local is not None, f"unknown order id={incoming.id}"

            match incoming.status:
                case OrderStatus.POSTED:
                    if local.status in (
                        OrderStatus.NEW,
                        OrderStatus.SUBMITTED,
                    ):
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

    def _on_position(self, account_id: Id, raw: str | bytes) -> None:
        msg = _POSITION_DECODER.decode(raw)
        for event in msg.to_position_events(account_id):
            self._sink.send_event(event)

    def _on_wallet(self, account_id: Id, raw: str | bytes) -> None:
        msg = _BALANCE_DECODER.decode(raw)
        for event in msg.to_balance_events(account_id):
            self._sink.send_event(event)

    def _amend_order(
        self,
        local: AnyOrder,
        incoming: BybitOrderDto,
    ) -> AnyOrder | None:
        qty_arg = incoming.qty if incoming.qty != local.qty else None

        match (local, incoming):
            case (LimitOrder(), _):
                price_arg = (
                    incoming.price if incoming.price != local.price else None
                )
                if qty_arg is None and price_arg is None:
                    return None

                return local.amend(qty=qty_arg, price=price_arg)

            case (StopOrder(), _):
                stop_arg = (
                    incoming.stop_price
                    if incoming.stop_price != local.stop_price
                    else None
                )
                if qty_arg is None and stop_arg is None:
                    return None

                return local.amend(qty=qty_arg, stop_price=stop_arg)

            case (StopLimitOrder(), _):
                stop_arg = (
                    incoming.stop_price
                    if incoming.stop_price != local.stop_price
                    else None
                )
                exec_arg = (
                    incoming.price
                    if incoming.price != local.exec_price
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
