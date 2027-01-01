# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

import msgspec

from avin.core.id import Id
from avin.domain.account.position import Position
from avin.domain.account.venue import Venue
from avin.domain.instrument.symbol import Symbol
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.money import Money
from avin.domain.order.order import AnyOrder


class Account(msgspec.Struct, frozen=True):
    id: Id
    venue: Venue
    name: str
    ext_id: str
    balances: tuple[Money, ...] = ()
    orders: tuple[AnyOrder, ...] = ()
    positions: tuple[Position, ...] = ()

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Account name cannot be empty")

        if not self.ext_id.strip():
            raise ValueError("Account external id cannot be empty")

        for order in self.orders:
            self._validate_order(order)

        for pos in self.positions:
            self._validate_position(pos)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Account):
            return NotImplemented

        return self.id == other.id

    def balance(self, currency: Currency) -> Money:
        for money in self.balances:
            if money.currency is currency:
                return money

        return Money(Amount.ZERO, currency)

    def set_balance(self, money: Money) -> Account:
        updated = [
            b for b in self.balances if b.currency is not money.currency
        ]
        updated.append(money)

        return msgspec.structs.replace(self, balances=tuple(updated))

    def remove_balance(self, currency: Currency) -> Account:
        updated = tuple(
            b for b in self.balances if b.currency is not currency
        )

        return msgspec.structs.replace(self, balances=updated)

    def with_balances(self, balances: Sequence[Money]) -> Account:
        by_currency: dict[Currency, Money] = {}
        for money in balances:
            by_currency[money.currency] = money

        return msgspec.structs.replace(
            self, balances=tuple(by_currency.values())
        )

    def order(self, order_id: Id) -> AnyOrder | None:
        for item in self.orders:
            if item.id == order_id:
                return item

        return None

    def orders_for(self, symbol: Symbol) -> tuple[AnyOrder, ...]:
        return tuple(o for o in self.orders if o.symbol == symbol)

    def set_order(self, order: AnyOrder) -> Account:
        self._validate_order(order)

        updated = [o for o in self.orders if o.id != order.id]
        updated.append(order)

        return msgspec.structs.replace(self, orders=tuple(updated))

    def remove_order(self, order_id: Id) -> Account:
        updated = tuple(o for o in self.orders if o.id != order_id)

        return msgspec.structs.replace(self, orders=updated)

    def with_orders(self, orders: Sequence[AnyOrder]) -> Account:
        by_id: dict[Id, AnyOrder] = {}
        for item in orders:
            self._validate_order(item)
            by_id[item.id] = item

        return msgspec.structs.replace(self, orders=tuple(by_id.values()))

    def position(self, symbol: Symbol) -> Position | None:
        for item in self.positions:
            if item.symbol == symbol:
                return item

        return None

    def set_position(self, pos: Position) -> Account:
        self._validate_position(pos)

        updated = [p for p in self.positions if p.symbol != pos.symbol]
        updated.append(pos)

        return msgspec.structs.replace(self, positions=tuple(updated))

    def remove_position(self, symbol: Symbol) -> Account:
        updated = tuple(p for p in self.positions if p.symbol != symbol)

        return msgspec.structs.replace(self, positions=updated)

    def with_positions(self, positions: Sequence[Position]) -> Account:
        by_symbol: dict[Symbol, Position] = {}
        for item in positions:
            self._validate_position(item)
            by_symbol[item.symbol] = item

        return msgspec.structs.replace(
            self,
            positions=tuple(by_symbol.values()),
        )

    def _validate_order(self, order: AnyOrder) -> None:
        if order.venue is not self.venue:
            raise ValueError(
                f"Order {order.id} venue {order.venue} "
                f"does not match account venue {self.venue}"
            )

        if order.account_id != self.id:
            raise ValueError(
                f"Order {order.id} account id {order.account_id} "
                f"does not match account id {self.id}"
            )

    def _validate_position(self, pos: Position) -> None:
        if pos.venue is not self.venue:
            raise ValueError(
                f"Position {pos.symbol} venue {pos.venue} "
                f"does not match account venue {self.venue}"
            )

        if pos.account_id != self.id:
            raise ValueError(
                f"Position {pos.symbol} account id {pos.account_id} "
                f"does not match account id {self.id}"
            )

    @classmethod
    def new(
        cls,
        venue: Venue,
        name: str,
        ext_id: str,
        balances: Sequence[Money] = (),
        orders: Sequence[AnyOrder] = (),
        positions: Sequence[Position] = (),
    ) -> Account:
        return cls(
            id=Id.new(),
            venue=venue,
            name=name,
            ext_id=ext_id,
            balances=tuple(balances),
            orders=tuple(orders),
            positions=tuple(positions),
        )
