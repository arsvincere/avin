# ────────────────────────────────────────────────────────────────────────────
#  Alex Avin
#  Инкрементальный вариант расчета волн Waves
# ────────────────────────────────────────────────────────────────────────────

import csv
import time
from enum import IntEnum
from pathlib import Path
from typing import override

import msgspec
from avin import Asset
from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.chrono.time import Time
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.feature.base_indicator import BaseIndicator
from avin.domain.market.price import Price
from avin.domain.market.price_range import PriceRange

SYMBOL = "BYBIT.PERPETUAL.BTCUSDT"
TF = TimeFrame.M5
FROM_TIME = "2025-01-01 00:00"
TILL_TIME = "2026-01-01 00:00"
COMMENT = "v1_inc"
RESULT_PATH = Path(__file__).parent / "results.csv"


# ----------------------------------------------------------------------------
# Domain models for Waves
# ----------------------------------------------------------------------------


class Rank(IntEnum):
    R1 = 1
    R2 = 2
    R3 = 3
    R4 = 4
    R5 = 5

    @override
    def __str__(self) -> str:
        return self.name

    def next(self) -> Rank | None:
        if self is Rank.R5:
            return None

        return Rank(self.value + 1)

    def prev(self) -> Rank | None:
        if self is Rank.R1:
            return None

        return Rank(self.value - 1)


class ExtremumKind(IntEnum):
    MIN = -1
    MAX = 1

    @override
    def __str__(self) -> str:
        return "Max" if self is ExtremumKind.MAX else "Min"

    @property
    def symbol(self) -> str:
        return "" if self is ExtremumKind.MAX else ""


class TrendKind(IntEnum):
    BEAR = -1
    BULL = 1

    @override
    def __str__(self) -> str:
        return "Bull" if self is TrendKind.BULL else "Bear"


R1, R2, R3, R4, R5 = Rank.R1, Rank.R2, Rank.R3, Rank.R4, Rank.R5
MIN, MAX = ExtremumKind.MIN, ExtremumKind.MAX


class Extremum(msgspec.Struct, frozen=True):
    t: Time
    rank: Rank
    kind: ExtremumKind
    price: float
    idx: int = 0

    @override
    def __str__(self) -> str:
        return f"Extremum {self.t} {self.rank} {self.kind} {self.price}"

    @property
    def ts(self) -> int:
        return self.t.ts

    @property
    def is_min(self) -> bool:
        return self.kind is ExtremumKind.MIN

    @property
    def is_max(self) -> bool:
        return self.kind is ExtremumKind.MAX

    @property
    def is_r1(self) -> bool:
        return self.rank is Rank.R1

    @property
    def is_r2(self) -> bool:
        return self.rank is Rank.R2

    @property
    def is_r3(self) -> bool:
        return self.rank is Rank.R3

    @property
    def is_r4(self) -> bool:
        return self.rank is Rank.R4

    @property
    def is_r5(self) -> bool:
        return self.rank is Rank.R5

    def with_rank(self, rank: Rank) -> Extremum:
        return Extremum(
            t=self.t,
            rank=rank,
            kind=self.kind,
            price=self.price,
            idx=self.idx,
        )


class Trend(msgspec.Struct, frozen=True):
    begin: Extremum
    end: Extremum
    length: int
    vol: float
    kind: TrendKind

    @override
    def __str__(self) -> str:
        sign = "+" if self.is_bull else "-"
        return (
            f"Trend {sign}{self.amp_p}% / {self.length} = {self.speed_p} "
            f"[vol: {self.vol} {self.begin.t} -> {self.end.t}]"
        )

    @property
    def rank(self) -> Rank:
        return Rank(min(self.begin.rank, self.end.rank))

    @property
    def is_bear(self) -> bool:
        return self.kind is TrendKind.BEAR

    @property
    def is_bull(self) -> bool:
        return self.kind is TrendKind.BULL

    @property
    def price_range(self) -> PriceRange:
        low = min(self.begin.price, self.end.price)
        high = max(self.begin.price, self.end.price)
        return PriceRange(Price(low), Price(high))

    @property
    def time_range(self) -> TimeRange:
        return TimeRange(self.begin.t, self.end.t)

    @property
    def amp(self) -> float:
        return abs(self.end.price - self.begin.price)

    @property
    def amp_n(self) -> float:
        return self.amp / self.begin.price

    @property
    def amp_p(self) -> float:
        return round(self.amp_n * 100.0, 2)

    @property
    def speed(self) -> float:
        return self.amp / self.length

    @property
    def speed_n(self) -> float:
        return self.amp_n / self.length

    @property
    def speed_p(self) -> float:
        return round(self.amp_p / self.length, 2)


# ----------------------------------------------------------------------------
# Incremental Waves indicator
# ----------------------------------------------------------------------------


class Waves(BaseIndicator):
    def __init__(self, chart: Chart) -> None:
        super().__init__("Waves")
        self._chart = chart

        self._prev_bar: Bar | None = None
        self._bar_idx: int = -1
        self._cum_vol: list[float] = []

        self._extr: dict[Rank, list[Extremum]] = {r: [] for r in Rank}
        self._extr_now: dict[Rank, Extremum | None] = {r: None for r in Rank}
        self._extr_prev: dict[Rank, Extremum | None] = {r: None for r in Rank}

        self._trends: dict[Rank, list[Trend]] = {r: [] for r in Rank}
        self._trend_now: dict[Rank, Trend | None] = {r: None for r in Rank}

        for bar in chart.bars:
            self._push_bar(bar)

        self.watch(chart, on_new=self._on_bar_new)

    def extr(self, rank: Rank, n: int = 0) -> Extremum | None:
        if n == 0:
            return self._extr_now[rank]

        items = self._extr[rank]
        if n < 0 or n > len(items):
            return None

        return items[-n]

    def trend(self, rank: Rank, n: int = 0) -> Trend | None:
        if n == 0:
            return self._trend_now[rank]

        items = self._trends[rank]
        if n < 0 or n > len(items):
            return None

        return items[-n]

    def extremums(self, rank: Rank) -> list[Extremum]:
        return self._extr[rank]

    def trends(self, rank: Rank) -> list[Trend]:
        return self._trends[rank]

    def _on_bar_new(self, chart: Chart, bar: Bar) -> None:
        self._push_bar(bar)

    def _push_bar(self, bar: Bar) -> None:
        self._bar_idx += 1
        idx = self._bar_idx
        prev_vol = self._cum_vol[-1] if self._cum_vol else 0.0
        self._cum_vol.append(prev_vol + bar.volume)

        prev = self._prev_bar
        if prev is None:
            self._prev_bar = bar
            if bar.is_bull:
                self._extr_now[R1] = Extremum(
                    bar.time, R1, MAX, bar.high, idx
                )
            else:
                self._extr_now[R1] = Extremum(bar.time, R1, MIN, bar.low, idx)
            return

        now = self._extr_now[R1]
        assert now is not None

        if now.is_max:
            if bar.high > prev.high:
                self._set_now(R1, Extremum(bar.time, R1, MAX, bar.high, idx))
            else:
                self._commit_extr(R1, now)
                self._set_now(R1, Extremum(bar.time, R1, MIN, bar.low, idx))
        elif bar.low < prev.low:
            self._set_now(R1, Extremum(bar.time, R1, MIN, bar.low, idx))
        else:
            self._commit_extr(R1, now)
            self._set_now(R1, Extremum(bar.time, R1, MAX, bar.high, idx))

        self._prev_bar = bar

    def _set_now(self, rank: Rank, extr: Extremum) -> None:
        self._extr_now[rank] = extr
        closed = self._extr[rank]
        if closed:
            self._trend_now[rank] = self._build_trend(closed[-1], extr)

    def _commit_extr(self, rank: Rank, extr: Extremum) -> None:
        closed = self._extr[rank]
        if closed:
            self._trends[rank].append(self._build_trend(closed[-1], extr))
        closed.append(extr)

        next_rank = rank.next()
        if next_rank is not None:
            self._push_rn(next_rank, extr)

    def _push_rn(self, rank: Rank, cur: Extremum) -> None:
        now = self._extr_now[rank]
        if now is None:
            self._extr_prev[rank] = cur
            self._set_now(rank, cur.with_rank(rank))
            return

        if cur.kind is not now.kind:
            self._extr_prev[rank] = cur
            return

        if now.is_max:
            if cur.price > now.price:
                self._set_now(rank, cur.with_rank(rank))
            else:
                prev = self._extr_prev[rank]
                assert prev is not None
                self._commit_extr(rank, now)
                self._set_now(rank, prev.with_rank(rank))
                self._extr_prev[rank] = cur
        elif cur.price < now.price:
            self._set_now(rank, cur.with_rank(rank))
        else:
            prev = self._extr_prev[rank]
            assert prev is not None
            self._commit_extr(rank, now)
            self._set_now(rank, prev.with_rank(rank))
            self._extr_prev[rank] = cur

    def _build_trend(self, e1: Extremum, e2: Extremum) -> Trend:
        length = e2.idx - e1.idx + 1
        vol = self._cum_vol[e2.idx] - (
            self._cum_vol[e1.idx - 1] if e1.idx > 0 else 0.0
        )
        kind = TrendKind.BULL if e1.price < e2.price else TrendKind.BEAR
        return Trend(
            begin=e1,
            end=e2,
            length=length,
            vol=vol,
            kind=kind,
        )


# ----------------------------------------------------------------------------
# Benchmark & Verification against waves.py
# ----------------------------------------------------------------------------


def verify_with_reference(chart: Chart, inc_waves: Waves) -> None:
    from waves_v0 import Waves as WavesRef

    ref_waves = WavesRef(chart)

    for r in Rank:
        ref_extrs = ref_waves.extremums(r)
        inc_extrs = inc_waves.extremums(r)
        assert len(inc_extrs) == len(ref_extrs), (
            f"{r} extr count mismatch: {len(inc_extrs)} != {len(ref_extrs)}"
        )
        for i, (re, ie) in enumerate(zip(ref_extrs, inc_extrs, strict=True)):
            assert (re.t, re.rank, re.kind, re.price) == (
                ie.t,
                ie.rank,
                ie.kind,
                ie.price,
            ), f"{r} extr[{i}] mismatch: {ie} != {re}"

        ref_now = ref_waves.extr(r, 0)
        inc_now = inc_waves.extr(r, 0)
        assert (ref_now is None) == (inc_now is None), (
            f"{r} now None mismatch"
        )
        if ref_now is not None and inc_now is not None:
            assert (
                ref_now.t,
                ref_now.rank,
                ref_now.kind,
                ref_now.price,
            ) == (
                inc_now.t,
                inc_now.rank,
                inc_now.kind,
                inc_now.price,
            ), f"{r} extr_now mismatch: {inc_now} != {ref_now}"

        ref_trends = ref_waves.trends(r)
        inc_trends = inc_waves.trends(r)
        assert len(inc_trends) == len(ref_trends), (
            f"{r} trend count mismatch: {len(inc_trends)} != {len(ref_trends)}"
        )
        for i, (rt, it) in enumerate(
            zip(ref_trends, inc_trends, strict=True)
        ):
            assert (
                rt.begin.t,
                rt.end.t,
                rt.length,
                round(rt.vol, 6),
                rt.kind,
            ) == (
                it.begin.t,
                it.end.t,
                it.length,
                round(it.vol, 6),
                it.kind,
            ), f"{r} trend[{i}] mismatch: {it} != {rt}"

        ref_tnow = ref_waves.trend(r, 0)
        inc_tnow = inc_waves.trend(r, 0)
        assert (ref_tnow is None) == (inc_tnow is None), (
            f"{r} trend_now None mismatch"
        )
        if ref_tnow is not None and inc_tnow is not None:
            assert (
                ref_tnow.begin.t,
                ref_tnow.end.t,
                ref_tnow.length,
                round(ref_tnow.vol, 6),
                ref_tnow.kind,
            ) == (
                inc_tnow.begin.t,
                inc_tnow.end.t,
                inc_tnow.length,
                round(inc_tnow.vol, 6),
                inc_tnow.kind,
            ), f"{r} trend_now mismatch: {inc_tnow} != {ref_tnow}"

    print("\nVERIFICATION: 100% match with reference waves_v0.py!")


def print_result(row: dict[str, object], waves: Waves) -> None:
    print(f"\nBENCH WAVES: {COMMENT}")
    print("-" * 40)
    print(f"created:   {row['created']}")
    print(f"comment:   {row['comment']}")
    print(f"symbol:    {row['symbol']}")
    print(f"tf:        {row['tf']}")
    print(f"range:     {row['begin']} -> {row['end']}")
    print(f"bars:      {row['bars']}")
    print()
    print(f"Load:      {row['load_sec']} sec")
    print(f"Calculate: {row['calc_sec']} sec")
    print(f"Total:     {row['total_sec']} sec")
    print()
    for r in Rank:
        extrs = len(waves.extremums(r))
        trends = len(waves.trends(r))
        print(f"{r}:        {extrs} extrs, {trends} trends")


def save_result(row: dict[str, object]) -> None:
    RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    exists = RESULT_PATH.exists()

    with RESULT_PATH.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(row.keys()))
        if not exists:
            writer.writeheader()
        writer.writerow(row)

    print(f"\nSaved: {RESULT_PATH}")


def main() -> None:
    t0 = time.perf_counter()
    asset = Asset(SYMBOL)
    tr = TimeRange(Time.from_str(FROM_TIME), Time.from_str(TILL_TIME))
    src_chart = asset.load_chart_range(TF, tr)
    t1 = time.perf_counter()

    chart = Chart(asset.symbol, TF)
    waves = Waves(chart)
    for bar in src_chart.bars:
        chart.add(bar)
    t2 = time.perf_counter()

    created_at = Time.now()
    row: dict[str, object] = {
        "created": created_at,
        "symbol": str(asset.symbol),
        "tf": str(chart.tf),
        "begin": tr.begin,
        "end": tr.end,
        "bars": len(chart),
        "load_sec": f"{t1 - t0:.3f}",
        "calc_sec": f"{t2 - t1:.3f}",
        "total_sec": f"{t2 - t0:.3f}",
        "comment": COMMENT,
    }

    print_result(row, waves)
    save_result(row)
    verify_with_reference(chart, waves)


if __name__ == "__main__":
    main()
