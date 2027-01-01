# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import logging

from avin import TimeRange
from avin.core.bus import Bus
from avin.domain.account.position import Position
from avin.domain.account.venue import Venue
from avin.domain.event.dto import OrderDto, PositionDto
from avin.domain.event.port import (
    FillEvent,
    OrderAmended,
    OrderCanceled,
    OrderPosted,
    OrderRejected,
    OrderTriggered,
    PositionClosed,
    PositionOpened,
    PositionUpdated,
)
from avin.domain.order.fill import Fill
from avin.domain.order.kind import OrderKind
from avin.domain.order.limit import LimitOrder
from avin.domain.order.market import MarketOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.runtime.kernel.protocol import Spawner
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class BybitAdapter:
    def __init__(self, bus: Bus, state: State, spawn: Spawner) -> None:
        self._bus = bus
        self._state = state
        self._spawn = spawn

    def adapt_position(self, dto: PositionDto) -> None:
        if dto.venue is not Venue.BYBIT:
            raise RuntimeError(f"Expected Venue.BYBIT, got {dto.venue}")

        account = self._state.account.require(dto.account_id)
        existing = account.position(dto.symbol)

        if dto.qty.is_zero or dto.dir is None:
            # Bybit шлет пустую позицию при выставлении ордера по инструменту
            if existing is None:
                return

            # Bybit шлет qty=0 позицию без direction по закрытым позициям
            self._bus.send(
                PositionClosed(
                    venue=dto.venue,
                    account_id=dto.account_id,
                    symbol=dto.symbol,
                )
            )
            return

        pos = Position(
            venue=dto.venue,
            account_id=dto.account_id,
            symbol=dto.symbol,
            dir=dto.dir,
            qty=dto.qty,
            avg_price=dto.avg_price,
        )

        if existing is None:
            self._bus.send(PositionOpened(pos))
        else:
            self._bus.send(PositionUpdated(pos))

    def adapt_order(self, dto: OrderDto) -> None:
        if dto.venue is not Venue.BYBIT:
            raise RuntimeError(f"Expected Venue.BYBIT, got {dto.venue}")

        account = self._state.account.require(dto.account_id)
        existing = account.order(dto.id)
        assert existing is not None
        fills = existing.fills

        match dto.status:
            case OrderStatus.NEW | OrderStatus.SUBMITTED:
                raise AssertionError(f"Unreachable order dto: {dto}")

            case OrderStatus.POSTED:
                order = _build_order(dto, fills)
                if existing.status.is_pending:
                    self._bus.send(OrderPosted(order))
                else:
                    self._bus.send(OrderAmended(order))

            case OrderStatus.TRIGGERED:
                assert isinstance(existing, (StopOrder, StopLimitOrder))
                if existing.status is OrderStatus.SUBMITTED:
                    existing = existing.post(dto.ext_id)

                order = existing.trigger(dto.ext_id)
                self._bus.send(OrderTriggered(order))

            case OrderStatus.PARTIAL:
                if _is_amended(existing, dto):
                    order = _build_order(dto, fills)
                    self._bus.send(OrderAmended(order))

            case OrderStatus.FILLED:
                if existing.filled_qty < dto.filled_qty:
                    self._spawn(self._wait_fills_from_port(dto))

            case OrderStatus.CANCELED:
                if existing.filled_qty < dto.filled_qty:
                    self._spawn(self._wait_fills_from_port(dto))
                else:
                    order = _build_order(dto, fills)
                    self._bus.send(OrderCanceled(order, dto.reject_reason))

            case OrderStatus.REJECTED:
                order = _build_order(dto, fills)
                reason = dto.reject_reason or "Rejected by Bybit"
                self._bus.send(OrderRejected(order, reason))

    async def _wait_fills_from_port(self, dto: OrderDto) -> None:
        await asyncio.sleep(0.5)

        # 1. проверяем fills после sleep - может уже прилетели
        account = self._state.account.require(dto.account_id)
        existing = account.order(dto.id)
        assert existing is not None
        if existing.filled_qty == dto.filled_qty:
            # значит fill долетел и OrderHandler все сделал
            if dto.status is OrderStatus.FILLED:
                return
            # fill долетел, стейт коректен, просто отправляем OrderCanceled
            if dto.status is OrderStatus.CANCELED:
                order = _build_order(dto, existing.fills)
                self._bus.send(OrderCanceled(order, dto.reject_reason))
                return

        # 2. Дотягиваем филы с порта
        log.warning(
            "Missing fills for order %s (%s < %s), fetching from port",
            dto.id,
            existing.filled_qty,
            dto.filled_qty,
        )

        port = self._state.port.exec_port(Venue.BYBIT)
        time_range = TimeRange.today()
        fetched = await port.fetch_fills_for(
            dto.account_id,
            time_range,
            filter_order_id=dto.id,
        )

        # Повторно забираем актуальный стейт после await
        account = self._state.account.require(dto.account_id)
        existing = account.order(dto.id)
        assert existing is not None

        known_ext_ids = {f.ext_id for f in existing.fills}
        missing = sorted(
            (f for f in fetched if f.ext_id not in known_ext_ids),
            key=lambda f: f.time,
        )
        for fill in missing:
            self._bus.send(FillEvent(fill))  # тут снова изменится стейт!

        if dto.status is OrderStatus.FILLED:  # OrderHandler все сделал уже
            return

        if dto.status is OrderStatus.CANCELED:
            account = self._state.account.require(dto.account_id)
            existing = account.order(dto.id)
            assert existing is not None
            assert existing.filled_qty == dto.filled_qty
            canceled = existing.cancel()
            self._bus.send(OrderCanceled(canceled, dto.reject_reason))


def _build_order(
    dto: OrderDto,
    fills: tuple[Fill, ...],
) -> AnyOrder:
    match dto.kind:
        case OrderKind.MARKET:
            return MarketOrder(
                id=dto.id,
                venue=dto.venue,
                account_id=dto.account_id,
                symbol=dto.symbol,
                side=dto.side,
                qty=dto.qty,
                reduce_only=dto.reduce_only,
                fills=fills,
                status=dto.status,
                ext_id=dto.ext_id,
            )

        case OrderKind.LIMIT:
            assert dto.price is not None
            return LimitOrder(
                id=dto.id,
                venue=dto.venue,
                account_id=dto.account_id,
                symbol=dto.symbol,
                side=dto.side,
                qty=dto.qty,
                price=dto.price,
                reduce_only=dto.reduce_only,
                tif=dto.tif,
                fills=fills,
                status=dto.status,
                ext_id=dto.ext_id,
            )

        case OrderKind.STOP:
            assert dto.stop_price is not None
            return StopOrder(
                id=dto.id,
                venue=dto.venue,
                account_id=dto.account_id,
                symbol=dto.symbol,
                side=dto.side,
                qty=dto.qty,
                stop_price=dto.stop_price,
                reduce_only=dto.reduce_only,
                fills=fills,
                status=dto.status,
                ext_id=dto.ext_id,
            )

        case OrderKind.STOP_LIMIT:
            assert dto.stop_price is not None
            assert dto.price is not None
            return StopLimitOrder(
                id=dto.id,
                venue=dto.venue,
                account_id=dto.account_id,
                symbol=dto.symbol,
                side=dto.side,
                qty=dto.qty,
                stop_price=dto.stop_price,
                exec_price=dto.price,
                reduce_only=dto.reduce_only,
                tif=dto.tif,
                fills=fills,
                status=dto.status,
                ext_id=dto.ext_id,
            )


def _is_amended(existing: AnyOrder, dto: OrderDto) -> bool:
    # Bybit никак не помечает измененный ордер и ордер постед первый раз.
    # Всегда присылает один и тот же статус POSTED с порта. Поэтому
    # тут по количеству и цене разгадываем изменился ордер или нет.
    # Если нет - то это первое ордер OrderPosted. Иначе - OrderAmended
    if existing.qty != dto.qty:
        return True

    match existing:
        case LimitOrder():
            return dto.price is not None and existing.price != dto.price
        case StopOrder():
            return (
                dto.stop_price is not None
                and existing.stop_price != dto.stop_price
            )
        case StopLimitOrder():
            price_changed = (
                dto.price is not None and existing.exec_price != dto.price
            )
            stop_changed = (
                dto.stop_price is not None
                and existing.stop_price != dto.stop_price
            )
            return price_changed or stop_changed
        case MarketOrder():
            return False
