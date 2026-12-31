# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from datetime import datetime as DateTime

import msgspec

from avin.domain.chrono.time import Time
from avin.domain.market.side import Side


class Tick(msgspec.Struct, frozen=True):
    time: Time
    side: Side
    price: float
    qty: float
    amount: float

    def __str__(self) -> str:
        return (
            f"Tick {self.time} {self.side} "
            f"{self.price} * {self.qty} = {self.amount}"
        )

    @property
    def dt(self) -> DateTime:
        return self.time.dt()

    @property
    def is_buy(self) -> bool:
        return self.side is Side.BUY

    @property
    def is_sell(self) -> bool:
        return self.side is Side.SELL
