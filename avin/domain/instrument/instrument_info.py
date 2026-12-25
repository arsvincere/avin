# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Any

import msgspec

from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.symbol import Symbol
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.currency import Currency
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity


class InstrumentInfo(msgspec.Struct, frozen=True):
    iid: InstrumentId
    name: str
    currency: Currency
    price_step: Price
    qty_step: Quantity
    raw_info: dict[str, Any] = msgspec.field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("InstrumentInfo name cannot be empty")

        if not self.currency.strip():
            raise ValueError("InstrumentInfo currency cannot be empty")

        if self.price_step <= Price.ZERO:
            raise ValueError(
                f"'price_step' must be > 0, got {self.price_step!r}"
            )

        if self.qty_step == Quantity.ZERO:
            raise ValueError(f"'qty_step' must be > 0, got {self.qty_step!r}")

    def __str__(self) -> str:
        return str(self.iid)

    @property
    def symbol(self) -> Symbol:
        return self.iid.symbol

    @property
    def provider(self) -> Provider:
        return self.iid.provider

    @property
    def exchange(self) -> Exchange:
        return self.iid.exchange

    @property
    def category(self) -> Category:
        return self.iid.category

    @property
    def ticker(self) -> Ticker:
        return self.iid.ticker

    def round_price(self, price: Price) -> Price:
        return price.round_to(self.price_step)

    def round_qty(self, qty: Quantity) -> Quantity:
        return qty.round_to(self.qty_step)
