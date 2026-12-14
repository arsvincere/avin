# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.core.id import Id
from avin.domain.account.venue import Venue
from avin.domain.chrono.time import SECOND, Time
from avin.domain.chrono.time_range import TimeRange
from avin.domain.instrument.symbol import Symbol
from avin.domain.market.amount import Amount
from avin.domain.market.direction import Direction
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.fill import Fill


class Trade(msgspec.Struct, frozen=True):
    venue: Venue
    symbol: Symbol
    strategy: str
    dir: Direction
    open_time: Time
    close_time: Time
    peak_qty: Quantity
    traded_qty: Quantity
    avg_entry_price: Price
    avg_exit_price: Price
    commission: Amount
    gross_pnl: Amount
    net_pnl: Amount
    fills: list[Fill]
    stop_loss: Price | None
    take_profit: Price | None
    id: Id

    def __post_init__(self) -> None:
        if len(self.fills) < 2:
            raise ValueError("Trade requires at least two fills")

        if self.peak_qty.is_zero or self.traded_qty.is_zero:
            raise ValueError("Trade quantities cannot be zero")

        if self.peak_qty > self.traded_qty:
            raise ValueError("Peak quantity cannot exceed traded quantity")

        if self.open_time > self.close_time:
            raise ValueError("Open time cannot be greater than close time")

    @property
    def entry_side(self) -> Side:
        return self.dir.entry_side

    @property
    def exit_side(self) -> Side:
        return self.dir.exit_side

    @property
    def entry_fills(self) -> list[Fill]:
        return [f for f in self.fills if f.side is self.entry_side]

    @property
    def exit_fills(self) -> list[Fill]:
        return [f for f in self.fills if f.side is self.exit_side]

    @property
    def time_range(self) -> TimeRange:
        return TimeRange(self.open_time, self.close_time)

    @property
    def efficiency(self) -> float:
        seconds = self.time_range.duration / SECOND
        if seconds < 1.0:
            seconds = 1.0

        return self.net_pnl.value / seconds

    @classmethod
    def from_fills(
        cls,
        venue: Venue,
        symbol: Symbol,
        strategy: str,
        dir: Direction,
        fills: list[Fill],
        stop_loss: Price | None = None,
        take_profit: Price | None = None,
    ) -> Trade:
        sorted_fills = sorted(fills, key=lambda f: f.time)
        entry_side = dir.entry_side
        exit_side = dir.exit_side

        peak_qty, traded_qty = _peak_and_traded_qty(sorted_fills, entry_side)

        entry_fills = [f for f in sorted_fills if f.side is entry_side]
        exit_fills = [f for f in sorted_fills if f.side is exit_side]

        entry_price = _avg_price(entry_fills)
        exit_price = _avg_price(exit_fills)

        commission = sum((f.commission for f in sorted_fills), Amount.ZERO)
        diff = (exit_price - entry_price) * dir
        gross_pnl = diff * traded_qty
        net_pnl = gross_pnl - commission

        return cls(
            venue=venue,
            symbol=symbol,
            strategy=strategy,
            dir=dir,
            open_time=sorted_fills[0].time,
            close_time=sorted_fills[-1].time,
            peak_qty=peak_qty,
            traded_qty=traded_qty,
            avg_entry_price=entry_price,
            avg_exit_price=exit_price,
            commission=commission,
            gross_pnl=gross_pnl,
            net_pnl=net_pnl,
            fills=sorted_fills,
            stop_loss=stop_loss,
            take_profit=take_profit,
            id=Id.new(),
        )


def _peak_and_traded_qty(
    fills: list[Fill],
    entry_side: Side,
) -> tuple[Quantity, Quantity]:
    running = Quantity.ZERO
    peak = Quantity.ZERO
    traded = Quantity.ZERO
    for f in fills:
        if f.side is entry_side:
            running += f.qty
            traded += f.qty
            if running > peak:
                peak = running
        else:
            if f.qty > running:
                raise ValueError("Position quantity cannot become negative")
            running -= f.qty

    if not running.is_zero:
        raise ValueError(
            f"Trade is not closed, remaining quantity: {running}"
        )

    return peak, traded


def _avg_price(fills: list[Fill]) -> Price:
    total_qty = sum((f.qty for f in fills), Quantity.ZERO)
    if total_qty.is_zero:
        raise ValueError("Total trade fill quantity cannot be zero")

    total_val = sum((f.amount for f in fills), Amount.ZERO)
    return total_val / total_qty
