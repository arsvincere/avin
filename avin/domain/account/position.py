# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.core.id import Id
from avin.domain.account.venue import Venue
from avin.domain.instrument.symbol import Symbol
from avin.domain.market.amount import Amount
from avin.domain.market.direction import Direction
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.order.fill import Fill


class Position(msgspec.Struct, frozen=True):
    venue: Venue
    account_id: Id
    symbol: Symbol
    dir: Direction
    qty: Quantity
    avg_price: Price

    def __post_init__(self) -> None:
        if self.qty == Quantity.ZERO:
            raise ValueError(f"Position quantity must be > 0, got {self.qty}")

    @property
    def amount(self) -> Amount:
        return self.qty * self.avg_price

    def unrealized_pnl(self, price: Price) -> Amount:
        diff = price - self.avg_price
        return diff * self.qty * int(self.dir)

    def pnl_percent(self, price: Price) -> float:
        entry_val = self.amount
        if entry_val.is_zero:
            return 0.0

        return (self.unrealized_pnl(price) / entry_val) * 100.0

    def apply_fill(self, fill: Fill) -> Position | None:
        if fill.venue is not self.venue:
            raise ValueError(
                f"Fill venue {fill.venue} does not match "
                f"position venue {self.venue}"
            )

        if fill.account_id != self.account_id:
            raise ValueError(
                f"Fill account id {fill.account_id} does not match "
                f"position account id {self.account_id}"
            )

        if fill.symbol != self.symbol:
            raise ValueError(
                f"Fill symbol {fill.symbol} does not match "
                f"position symbol {self.symbol}"
            )

        if fill.side is self.dir.entry_side:
            new_qty = self.qty + fill.qty
            new_amount = self.amount + fill.amount
            return msgspec.structs.replace(
                self,
                qty=new_qty,
                avg_price=new_amount / new_qty,
            )

        if fill.qty == self.qty:
            return None

        if fill.qty < self.qty:
            return msgspec.structs.replace(self, qty=self.qty - fill.qty)

        return msgspec.structs.replace(
            self,
            dir=self.dir.opposite,
            qty=fill.qty - self.qty,
            avg_price=fill.price,
        )

    @classmethod
    def from_fill(cls, fill: Fill) -> Position:
        return cls(
            venue=fill.venue,
            account_id=fill.account_id,
            symbol=fill.symbol,
            dir=Direction.from_side(fill.side),
            qty=fill.qty,
            avg_price=fill.price,
        )
