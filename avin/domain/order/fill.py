# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.core.id import Id
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.market.venue import Venue
from avin.domain.time.time import Time


class Fill(msgspec.Struct, frozen=True):
    id: Id
    venue: Venue
    account_id: Id
    order_id: Id
    iid: InstrumentId
    time: Time
    side: Side
    price: Price
    qty: Quantity
    commission: Amount
    ext_id: str

    def __post_init__(self) -> None:
        if self.qty == Quantity.ZERO:
            raise ValueError(f"Fill quantity must be > 0, got {self.qty}")

    @property
    def amount(self) -> Amount:
        return self.price * self.qty

    @classmethod
    def new(
        cls,
        venue: Venue,
        account_id: Id,
        order_id: Id,
        iid: InstrumentId,
        time: Time,
        side: Side,
        price: Price,
        qty: Quantity,
        commission: Amount,
        ext_id: str,
    ) -> Fill:
        return cls(
            id=Id.new(),
            venue=venue,
            account_id=account_id,
            order_id=order_id,
            iid=iid,
            time=time,
            side=side,
            price=price,
            qty=qty,
            commission=commission,
            ext_id=ext_id,
        )
