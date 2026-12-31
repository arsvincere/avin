# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

import msgspec

from avin.domain.footprint.tick import Tick
from avin.domain.market.side import Side


class Bin(msgspec.Struct, frozen=True):
    price: float
    vol: float
    vol_b: float
    vol_s: float
    amount: float
    amount_b: float
    amount_s: float
    trades: int
    trades_b: int
    trades_s: int

    def __str__(self) -> str:
        return (
            f"Bin {self.price}: "
            f"vol={self.vol} ({self.vol_b}/{self.vol_s}) "
            f"amount={self.amount} ({self.amount_b}/{self.amount_s}) "
            f"trades={self.trades} ({self.trades_b}/{self.trades_s})"
        )

    @property
    def vol_delta(self) -> float:
        return self.vol_b - self.vol_s

    @property
    def amount_delta(self) -> float:
        return self.amount_b - self.amount_s

    @property
    def buy_n(self) -> float:
        if self.vol == 0.0:
            return 0.0

        return self.vol_b / self.vol

    @property
    def buy_p(self) -> float:
        return round(self.buy_n * 100.0, 2)

    @property
    def sell_n(self) -> float:
        if self.vol == 0.0:
            return 0.0

        return self.vol_s / self.vol

    @property
    def sell_p(self) -> float:
        return round(self.sell_n * 100.0, 2)

    @property
    def disb_n(self) -> float:
        if self.vol == 0.0:
            return 0.0

        return self.vol_delta / self.vol

    @property
    def disb_p(self) -> float:
        return round(self.disb_n * 100.0, 2)

    def add(self, tick: Tick) -> Bin:
        assert tick.price == self.price

        if tick.side is Side.BUY:
            return msgspec.structs.replace(
                self,
                vol=self.vol + tick.qty,
                vol_b=self.vol_b + tick.qty,
                amount=self.amount + tick.amount,
                amount_b=self.amount_b + tick.amount,
                trades=self.trades + 1,
                trades_b=self.trades_b + 1,
            )

        return msgspec.structs.replace(
            self,
            vol=self.vol + tick.qty,
            vol_s=self.vol_s + tick.qty,
            amount=self.amount + tick.amount,
            amount_s=self.amount_s + tick.amount,
            trades=self.trades + 1,
            trades_s=self.trades_s + 1,
        )

    @classmethod
    def from_ticks(cls, ticks: Sequence[Tick]) -> Bin:
        assert ticks

        price = ticks[0].price
        vol_b = 0.0
        vol_s = 0.0
        amount_b = 0.0
        amount_s = 0.0
        trades_b = 0
        trades_s = 0

        for tick in ticks:
            assert tick.price == price

            if tick.side is Side.BUY:
                vol_b += tick.qty
                amount_b += tick.amount
                trades_b += 1
            else:
                vol_s += tick.qty
                amount_s += tick.amount
                trades_s += 1

        return cls(
            price=price,
            vol=vol_b + vol_s,
            vol_b=vol_b,
            vol_s=vol_s,
            amount=amount_b + amount_s,
            amount_b=amount_b,
            amount_s=amount_s,
            trades=trades_b + trades_s,
            trades_b=trades_b,
            trades_s=trades_s,
        )
