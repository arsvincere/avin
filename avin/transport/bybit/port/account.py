# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.chrono.time_range import TimeRange
from avin.domain.event.dto import OrderDto
from avin.domain.market.money import Money
from avin.domain.order.fill import Fill
from avin.domain.order.kind import OrderKind
from avin.domain.order.limit import LimitOrder
from avin.domain.order.market import MarketOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.transport.bybit.outbound._mapper import OutMapper
from avin.transport.bybit.wire.http import BybitHttp
from avin.transport.registry import PortRegistry


class BybitAccount:
    def __init__(
        self,
        http: BybitHttp,
        registry: PortRegistry,
    ) -> None:
        self._http = http
        self._registry = registry

    async def fetch_accounts(self) -> list[Account]:
        account_resp = await self._http.fetch_account_info()
        if account_resp.ext_id in self._registry.account_ext_ids:
            account_id = self._registry.account_id(account_resp.ext_id)
        else:
            account_id = Id.new()
            self._registry.register(account_id, account_resp.ext_id)

        balances, orders, positions = await asyncio.gather(
            self.fetch_balances(account_id),
            self.fetch_orders(account_id),
            self.fetch_positions(account_id),
        )

        account = account_resp.to_account(
            account_id=account_id,
            balances=balances,
            orders=orders,
            positions=positions,
        )

        return [account]

    async def fetch_balances(self, account_id: Id) -> list[Money]:
        # TODO: спотовые активы они у бабита приходят как балансы и пока
        # скипаются в BybitBalanceItem.to_money позже их нужно
        # маппить в Position(Category.SPOT)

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
            perp_orders_resp,
            spot_fills_resp,
            perp_fills_resp,
        ) = await asyncio.gather(
            self._http.fetch_open_orders("spot"),
            self._http.fetch_open_orders("linear", settle_coin="USDT"),
            self._http.fetch_fill_history("spot", from_ms, till_ms),
            self._http.fetch_fill_history("linear", from_ms, till_ms),
        )

        spot_fills = spot_fills_resp.to_fills(account_id)
        perp_fills = perp_fills_resp.to_fills(account_id)
        spot_order_dtos = spot_orders_resp.to_dtos(account_id)
        perp_order_dtos = perp_orders_resp.to_dtos(account_id)

        spot_orders = _assemble_orders(spot_order_dtos, spot_fills)
        perp_orders = _assemble_orders(perp_order_dtos, perp_fills)

        return [*spot_orders, *perp_orders]

    async def fetch_positions(self, account_id: Id) -> list[Position]:
        self._registry.validate_account(account_id)
        resp = await self._http.fetch_positions("linear", settle_coin="USDT")
        return resp.to_positions(account_id)

    async def fetch_orders_for(
        self,
        account_id: Id,
        time_range: TimeRange,
    ) -> list[AnyOrder]:
        # TODO: Bybit API limits range to 7 days

        self._registry.validate_account(account_id)
        if time_range.is_empty:
            raise ValueError("Cannot fetch orders for empty time range")

        start = OutMapper.time(time_range.begin)
        finish = OutMapper.time(time_range.end) - 1

        (
            spot_orders_resp,
            perp_orders_resp,
            spot_fills_resp,
            perp_fills_resp,
        ) = await asyncio.gather(
            self._http.fetch_order_history("spot", start, finish),
            self._http.fetch_order_history("linear", start, finish),
            self._http.fetch_fill_history("spot", start, finish),
            self._http.fetch_fill_history("linear", start, finish),
        )
        spot_fills = spot_fills_resp.to_fills(account_id)
        perp_fills = perp_fills_resp.to_fills(account_id)
        spot_order_dtos = spot_orders_resp.to_dtos(account_id)
        perp_order_dtos = perp_orders_resp.to_dtos(account_id)

        spot_orders = _assemble_orders(spot_order_dtos, spot_fills)
        perp_orders = _assemble_orders(perp_order_dtos, perp_fills)

        return [*spot_orders, *perp_orders]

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

        start = OutMapper.time(time_range.begin)
        finish = OutMapper.time(time_range.end) - 1
        link_id = (
            str(filter_order_id) if filter_order_id is not None else None
        )

        spot_resp, perp_resp = await asyncio.gather(
            self._http.fetch_fill_history("spot", start, finish, link_id),
            self._http.fetch_fill_history("linear", start, finish, link_id),
        )
        spot_fills = spot_resp.to_fills(account_id)
        perp_fills = perp_resp.to_fills(account_id)

        return [*spot_fills, *perp_fills]


def _assemble_orders(
    dtos: list[OrderDto],
    fills: list[Fill],
) -> list[AnyOrder]:
    fills_by_order: dict[Id, list[Fill]] = {}
    for fill in fills:
        fills_by_order.setdefault(fill.order_id, []).append(fill)

    orders: list[AnyOrder] = []
    for dto in dtos:
        order_fills = tuple(
            sorted(
                fills_by_order.get(dto.id, ()),
                key=lambda f: f.time,
            )
        )
        orders.append(_assemble_order(dto, order_fills))

    return orders


def _assemble_order(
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
            is_triggered = dto.status in _TRIGGERED_STATUSES
            order = StopOrder(
                id=dto.id,
                venue=dto.venue,
                account_id=dto.account_id,
                symbol=dto.symbol,
                side=dto.side,
                qty=dto.qty,
                stop_price=dto.stop_price,
                reduce_only=dto.reduce_only,
                fills=(),
                status=OrderStatus.POSTED if is_triggered else dto.status,
                ext_id=dto.ext_id,
            )
            if is_triggered:
                order = order.trigger()
                for fill in fills:
                    order = order.apply_fill(fill)
            return order

        case OrderKind.STOP_LIMIT:
            assert dto.stop_price is not None
            assert dto.price is not None
            is_triggered = dto.status in _TRIGGERED_STATUSES
            order = StopLimitOrder(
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
                fills=(),
                status=OrderStatus.POSTED if is_triggered else dto.status,
                ext_id=dto.ext_id,
            )
            if is_triggered:
                order = order.trigger(dto.ext_id)
                for fill in fills:
                    order = order.apply_fill(fill)
            return order


_TRIGGERED_STATUSES: frozenset[OrderStatus] = frozenset(
    {
        OrderStatus.TRIGGERED,
        OrderStatus.PARTIAL,
        OrderStatus.FILLED,
    }
)
