# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Iterator, Sequence

import msgspec

from avin.domain.chrono.time import Time
from avin.domain.footprint.bin import Bin
from avin.domain.footprint.tick import Tick
from avin.domain.market.side import Side


class Cluster(msgspec.Struct):
    time: Time
    open: float
    high: float
    low: float
    close: float
    vol: float
    vol_b: float
    vol_s: float
    amount: float
    amount_b: float
    amount_s: float
    trades: int
    trades_b: int
    trades_s: int
    poc: Bin
    _bins: dict[float, Bin]
    _last_bin: Bin
    _sorted_bins: tuple[Bin, ...] | None = None

    def __len__(self) -> int:
        return len(self._bins)

    def __iter__(self) -> Iterator[Bin]:
        return iter(self.bins)

    def __contains__(self, price: float) -> bool:
        return price in self._bins

    def __getitem__(self, price: float) -> Bin:
        return self._bins[price]

    def __str__(self) -> str:
        return (
            f"Cluster {self.time} "
            f"[{self.open} {self.high} {self.low} {self.close}] "
            f"vol={self.vol} delta={self.vol_delta} poc={self.poc.price}"
        )

    @property
    def bins(self) -> tuple[Bin, ...]:
        if self._sorted_bins is None:
            self._sorted_bins = tuple(
                self._bins[p] for p in sorted(self._bins)
            )

        return self._sorted_bins

    @property
    def buy_n(self) -> float:
        assert self.vol != 0.0
        return self.vol_b / self.vol

    @property
    def buy_p(self) -> float:
        return round(self.buy_n * 100.0, 2)

    @property
    def sell_n(self) -> float:
        assert self.vol != 0.0
        return self.vol_s / self.vol

    @property
    def sell_p(self) -> float:
        return round(self.sell_n * 100.0, 2)

    @property
    def vol_delta(self) -> float:
        return self.vol_b - self.vol_s

    @property
    def amount_delta(self) -> float:
        return self.amount_b - self.amount_s

    @property
    def disb_n(self) -> float:
        assert self.vol != 0.0
        return self.vol_delta / self.vol

    @property
    def disb_p(self) -> float:
        return round(self.disb_n * 100.0, 2)

    @property
    def body_p(self) -> float:
        return round((self.close - self.open) / self.open * 100.0, 2)

    @property
    def range_p(self) -> float:
        return round((self.high - self.low) / self.low * 100.0, 2)

    @property
    def vwap(self) -> float:
        assert self.vol != 0.0
        return self.amount / self.vol

    @property
    def vwap_b(self) -> float:
        if self.vol_b == 0.0:
            return 0.0

        return self.amount_b / self.vol_b

    @property
    def vwap_s(self) -> float:
        if self.vol_s == 0.0:
            return 0.0

        return self.amount_s / self.vol_s

    def get(self, price: float) -> Bin | None:
        return self._bins.get(price)

    def add(self, tick: Tick) -> None:
        price = tick.price

        if price > self.high:
            self.high = price
        elif price < self.low:
            self.low = price
        self.close = price

        self.vol += tick.qty
        self.amount += tick.amount
        self.trades += 1

        if tick.side is Side.BUY:
            self.vol_b += tick.qty
            self.amount_b += tick.amount
            self.trades_b += 1
        else:
            self.vol_s += tick.qty
            self.amount_s += tick.amount
            self.trades_s += 1

        if price == self._last_bin.price:
            updated = self._last_bin.add(tick)
            self._bins[price] = updated
            self._last_bin = updated
            if updated.vol > self.poc.vol:
                self.poc = updated
            return

        existing = self._bins.get(price)
        if existing is None:
            updated = Bin.from_ticks((tick,))
            self._sorted_bins = None
        else:
            updated = existing.add(tick)

        self._bins[price] = updated
        self._last_bin = updated
        if updated.vol > self.poc.vol:
            self.poc = updated

    @classmethod
    def from_ticks(
        cls,
        ticks: Sequence[Tick],
        time: Time | None = None,
    ) -> Cluster:
        assert ticks

        first = ticks[0]
        cluster_time = time if time is not None else first.time
        first_bin = Bin.from_ticks((first,))

        cluster = cls(
            time=cluster_time,
            open=first.price,
            high=first.price,
            low=first.price,
            close=first.price,
            vol=first.qty,
            vol_b=first_bin.vol_b,
            vol_s=first_bin.vol_s,
            amount=first.amount,
            amount_b=first_bin.amount_b,
            amount_s=first_bin.amount_s,
            trades=1,
            trades_b=first_bin.trades_b,
            trades_s=first_bin.trades_s,
            poc=first_bin,
            _bins={first.price: first_bin},
            _last_bin=first_bin,
            _sorted_bins=(first_bin,),
        )

        for tick in ticks[1:]:
            cluster.add(tick)

        return cluster
