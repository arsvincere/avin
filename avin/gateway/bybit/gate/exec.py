# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import logging
from typing import Any

import msgspec

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.event.account import (
    AccountSynced,
    AllAccountsSynced,
    BalancesSynced,
)
from avin.domain.event.order import (
    FillEvent,
    OrderAmended,
    OrderCanceled,
    OrderFilled,
    OrderPosted,
    OrderRejected,
)
from avin.domain.event.position import (
    PositionClosed,
    PositionOpened,
    PositionUpdated,
)
from avin.domain.event.protocol import EventSink
from avin.domain.instrument.category import Category
from avin.domain.market.venue import Venue
from avin.domain.order.fill import Fill
from avin.domain.order.limit import LimitOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.gateway.bybit.error import BybitHttpError
from avin.gateway.bybit.mapper.facade import Mapper
from avin.gateway.bybit.transport.http import BybitHttp
from avin.gateway.bybit.transport.ws import BybitWs

log = logging.getLogger(__name__)

_PRIVATE_TOPICS = ("order", "execution", "position", "wallet")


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
        self._account: Account | None = None
        self._syncing = False
        self._buffer: list[tuple[str, dict[str, Any]]] = []
        self._resync_task: asyncio.Task[None] | None = None

    @property
    def venue(self) -> Venue:
        return Venue.BYBIT

    @property
    def accounts(self) -> tuple[Account, ...]:
        if self._account is None:
            raise RuntimeError("Bybit account is not synchronized")

        return (self._account,)

    def account(self, name: str) -> Account | None:
        if self._account is None:
            raise RuntimeError("Bybit account is not synchronized")

        if self._account.name == name:
            return self._account

        return None

    async def start_stream(self) -> None:
        await self._ws.subscribe_private(_PRIVATE_TOPICS)

    def reset_stream(self) -> None:
        self._buffer.clear()
        self._syncing = False
        if self._resync_task is not None and not self._resync_task.done():
            self._resync_task.cancel()

    async def sync_all_accounts(self) -> tuple[Account, ...]:
        account = await self._sync(self._account)
        self._sink.send_event(AllAccountsSynced(Venue.BYBIT, (account,)))
        return (account,)

    async def sync_account(self, account: Account) -> Account:
        if self._account is not None and account.id != self._account.id:
            raise ValueError(
                f"Unknown Bybit account id {account.id} "
                f"(active account is {self._account.id})"
            )

        synced = await self._sync(account)
        self._sink.send_event(AccountSynced(synced))
        return synced

    async def post_order(self, order: AnyOrder) -> None:
        acc = self._require_account(order.account_id)
        if acc.order(order.id) is None:
            self._account = acc.set_order(order)

        payload = Mapper.to_bybit_post_payload(order)
        try:
            await self._http.post_order(payload)
        except BybitHttpError as exc:
            current = self._require_account(order.account_id)
            existing = current.order(order.id)
            if existing is not None:
                self._account = current.remove_order(order.id)
                rejected = (
                    existing.reject()
                    if existing.status.can_set(OrderStatus.REJECTED)
                    else existing
                )
            else:
                rejected = order.reject()

            self._sink.send_event(OrderRejected(rejected, str(exc)))

    async def amend_order(self, order: AnyOrder) -> None:
        self._require_account(order.account_id)
        payload = Mapper.to_bybit_amend_payload(order)
        await self._http.amend_order(payload)

    async def cancel_order(self, order: AnyOrder) -> None:
        self._require_account(order.account_id)
        payload = Mapper.to_bybit_cancel_payload(order)
        await self._http.cancel_order(payload)

    def on_message(self, tag: str, msg: dict[str, Any]) -> None:
        # Пока идёт REST-синхронизация аккаунта, складываем входящие сообщения
        # WS в буфер. Это исключает гонку инициализации (когда стрим уже
        # запущен, а _account ещё не загружен) и не даёт запустить повторную
        # синхронизацию из-за событий, прилетевших в момент снимка. После
        # завершения REST-запросов буфер будет проигран поверх актуального
        # снимка, а идемпотентные обработчики отбросят дубли.
        if self._syncing:
            self._buffer.append((tag, msg))
            return

        if self._account is None:
            log.warning(
                f"BybitExec received WS '{tag}' before account sync, "
                f"scheduling resync"
            )
            self._schedule_resync()
            return

        match tag:
            case "execution":
                self._on_execution(msg)
            case "order":
                self._on_order(msg)
            case "position":
                self._on_position(msg)
            case "wallet":
                self._on_wallet(msg)
            case _:
                log.debug(f"Unhandled Bybit private topic: {tag}")

    # ── Sync & Reconciliation ───────────────────────────────────────────────

    async def _sync(self, current: Account | None) -> Account:
        self._syncing = True
        self._buffer.clear()
        try:
            (
                api_info,
                raw_balances,
                raw_spot_orders,
                raw_linear_orders,
                raw_linear_positions,
            ) = await asyncio.gather(
                self._http.fetch_account_info(),
                self._http.fetch_wallet_balance("UNIFIED"),
                self._http.fetch_open_orders("spot"),
                self._http.fetch_open_orders("linear"),
                self._http.fetch_positions("linear", settle_coin="USDT"),
            )
            account_id = current.id if current is not None else Id.new()
            ext_id = str(api_info.get("userID", "")).strip() or "bybit-uta"
            note = str(api_info.get("note", "")).strip()
            name = (
                current.name
                if current is not None
                else (note or "Bybit Unified")
            )

            balances = Mapper.from_bybit_balances(raw_balances)
            spot_orders = Mapper.from_bybit_http_orders(
                account_id, "spot", raw_spot_orders
            )
            linear_orders = Mapper.from_bybit_http_orders(
                account_id, "linear", raw_linear_orders
            )
            positions = Mapper.from_bybit_positions(
                account_id, "linear", raw_linear_positions
            )

            account = Account(
                id=account_id,
                venue=Venue.BYBIT,
                name=name,
                ext_id=ext_id,
                balances=tuple(balances),
                orders=tuple([*spot_orders, *linear_orders]),
                positions=tuple(positions),
            )
            self._account = account
            return account
        finally:
            self._syncing = False
            pending = list(self._buffer)
            self._buffer.clear()
            for tag, msg in pending:
                self.on_message(tag, msg)

    def _schedule_resync(self) -> None:
        if self._syncing:
            return

        if self._resync_task is not None and not self._resync_task.done():
            return

        self._resync_task = asyncio.create_task(self._run_resync())

    async def _run_resync(self) -> None:
        try:
            account = await self._sync(self._account)
            self._sink.send_event(AccountSynced(account))
        except Exception as exc:
            log.error(f"BybitExec background resync failed: {exc}")

    def _require_account(self, account_id: Id) -> Account:
        if self._account is None:
            raise RuntimeError("Bybit account is not synchronized")

        if self._account.id != account_id:
            raise ValueError(
                f"Account id {account_id} does not match "
                f"Bybit account id {self._account.id}"
            )

        return self._account

    # ── Stream Handlers ─────────────────────────────────────────────────────

    def _on_execution(self, msg: dict[str, Any]) -> None:
        acc = self._account
        if acc is None:
            return

        fills = Mapper.from_bybit_ws_fills(acc.id, msg)
        for fill in fills:
            order = acc.order(fill.order_id)
            if order is None:
                log.warning(
                    f"Bybit execution for unknown order "
                    f"id={fill.order_id}, scheduling resync"
                )
                self._schedule_resync()
                continue

            if any(f.ext_id == fill.ext_id for f in order.fills):
                continue

            updated_order = order.apply_fill(fill)
            if updated_order.is_closed:
                acc = acc.remove_order(updated_order.id)
            else:
                acc = acc.set_order(updated_order)

            self._account = acc
            self._sink.send_event(FillEvent(fill))
            if updated_order.status is OrderStatus.FILLED:
                self._sink.send_event(OrderFilled(updated_order))

            if fill.iid.category is Category.PERPETUAL:
                acc = self._apply_fill_to_position(acc, fill)
                self._account = acc

    def _apply_fill_to_position(self, acc: Account, fill: Fill) -> Account:
        existing = acc.position(fill.iid)
        if existing is None:
            opened = Position.from_fill(fill)
            acc = acc.set_position(opened)
            self._sink.send_event(PositionOpened(opened))
            return acc

        updated = existing.apply_fill(fill)
        if updated is None:
            acc = acc.remove_position(fill.iid)
            self._sink.send_event(PositionClosed(acc.venue, acc.id, fill.iid))
            return acc

        acc = acc.set_position(updated)
        self._sink.send_event(PositionUpdated(updated))
        return acc

    def _on_order(self, msg: dict[str, Any]) -> None:
        acc = self._account
        if acc is None:
            return

        incoming_orders = Mapper.from_bybit_ws_orders(acc.id, msg)
        for incoming in incoming_orders:
            local = acc.order(incoming.id)
            match incoming.status:
                case OrderStatus.POSTED:
                    if local is None:
                        log.warning(
                            f"Bybit posted unknown order "
                            f"id={incoming.id}, scheduling resync"
                        )
                        self._schedule_resync()
                        continue

                    if local.status is OrderStatus.NEW:
                        assert incoming.ext_id is not None
                        posted = local.post(incoming.ext_id)
                        acc = acc.set_order(posted)
                        self._account = acc
                        self._sink.send_event(OrderPosted(posted))
                        continue

                    amended = self._try_amend(local, incoming)
                    if amended is not None:
                        acc = acc.set_order(amended)
                        self._account = acc
                        self._sink.send_event(OrderAmended(amended))

                case OrderStatus.FILLED:
                    if local is None:
                        continue

                    if local.status.can_set(OrderStatus.FILLED):
                        filled = msgspec.structs.replace(
                            local,
                            ext_id=local.ext_id or incoming.ext_id,
                            status=OrderStatus.FILLED,
                        )
                        acc = acc.remove_order(filled.id)
                        self._account = acc
                        self._sink.send_event(OrderFilled(filled))

                case OrderStatus.CANCELED:
                    if local is None:
                        continue

                    if local.status.can_set(OrderStatus.CANCELED):
                        canceled = local.cancel()
                        acc = acc.remove_order(canceled.id)
                        self._account = acc
                        self._sink.send_event(OrderCanceled(canceled, None))

                case OrderStatus.REJECTED:
                    if local is None:
                        continue

                    if local.status.can_set(OrderStatus.REJECTED):
                        rejected = local.reject()
                        acc = acc.remove_order(rejected.id)
                        self._account = acc
                        self._sink.send_event(
                            OrderRejected(rejected, "Rejected by Bybit")
                        )

                case _:
                    log.debug(
                        f"Unhandled Bybit order status: {incoming.status}"
                    )

    def _on_position(self, msg: dict[str, Any]) -> None:
        acc = self._account
        if acc is None:
            return

        events = Mapper.from_bybit_ws_positions(acc.id, msg)
        for event in events:
            match event:
                case PositionUpdated(position=incoming):
                    local = acc.position(incoming.iid)
                    if local == incoming:
                        continue

                    log.warning(
                        f"Bybit position mismatch for {incoming.iid}: "
                        f"local={local}, ws={incoming}; scheduling resync"
                    )
                    self._schedule_resync()
                    return

                case PositionClosed(iid=iid):
                    if acc.position(iid) is None:
                        continue

                    log.warning(
                        f"Bybit position closed mismatch for {iid}, "
                        f"scheduling resync"
                    )
                    self._schedule_resync()
                    return

    def _on_wallet(self, msg: dict[str, Any]) -> None:
        acc = self._account
        if acc is None:
            return

        balances = Mapper.from_bybit_ws_balances(msg)
        if not balances:
            return

        updated = acc.with_balances(balances)
        if updated.balances == acc.balances:
            return

        self._account = updated
        self._sink.send_event(BalancesSynced(updated))

    def _try_amend(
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
                return None
