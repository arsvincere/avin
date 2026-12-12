# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.direction import Direction
from avin.domain.market.money import Money
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity

from tests._factories.instrument import make_iid


def make_position(
    iid: str | InstrumentId = "BYBIT.PERPETUAL.BTCUSDT",
    *,
    dir: Direction = Direction.LONG,
    qty: float = 1.0,
    avg_price: float = 50000.0,
) -> Position:
    resolved_iid = iid if isinstance(iid, InstrumentId) else make_iid(iid)
    return Position(
        iid=resolved_iid,
        dir=dir,
        qty=Quantity(qty),
        avg_price=Price(avg_price),
    )


def make_account(
    name: str = "Main",
    *,
    ext_id: str = "acc_1",
    usdt: float | None = None,
) -> Account:
    acc = Account.new(name=name, ext_id=ext_id)
    if usdt is not None:
        acc.set_balance(Money(Amount(usdt), Currency.USDT))
    return acc
