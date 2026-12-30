# ────────────────────────────────────────────────────────────────────────────
#  Alex Avin
#  Инкрементальный вариант расчета волн Waves (v3)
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
COMMENT = "v3_inc"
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
_RANKS: tuple[Rank, ...] = (R1, R2, R3, R4, R5)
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
# Incremental Waves indicator (v3)
# ----------------------------------------------------------------------------


class Waves(BaseIndicator):
    def __init__(self, chart: Chart) -> None:
        super().__init__("Waves")
        self._chart = chart

        self._prev_bar: Bar | None = None
        self._bar_idx: int = -1
        self._cum_vol: list[float] = []

        self._extr: list[list[Extremum]] = [[] for _ in range(5)]
        self._extr_now: list[Extremum | None] = [None] * 5
        self._extr_prev: list[Extremum | None] = [None] * 5
        self._trends: list[list[Trend]] = [[] for _ in range(5)]

        push_bar = self._push_bar
        for bar in chart.bars:
            push_bar(bar)

        self.watch(chart, on_new=self._on_bar_new)

    def extr(self, rank: Rank, n: int = 0) -> Extremum | None:
        lvl = rank - 1
        if n == 0:
            return self._extr_now[lvl]

        items = self._extr[lvl]
        if n < 0 or n > len(items):
            return None

        return items[-n]

    def trend(self, rank: Rank, n: int = 0) -> Trend | None:
        lvl = rank - 1
        if n == 0:
            closed = self._extr[lvl]
            now = self._extr_now[lvl]
            if not closed or now is None:
                return None
            return self._build_trend(closed[-1], now)

        items = self._trends[lvl]
        if n < 0 or n > len(items):
            return None

        return items[-n]

    def extremums(self, rank: Rank) -> list[Extremum]:
        return self._extr[rank - 1]

    def trends(self, rank: Rank) -> list[Trend]:
        return self._trends[rank - 1]

    def _on_bar_new(self, chart: Chart, bar: Bar) -> None:
        self._push_bar(bar)

    def _push_bar(self, bar: Bar) -> None:
        self._bar_idx += 1
        idx = self._bar_idx
        cum_vol = self._cum_vol
        prev_vol = cum_vol[-1] if cum_vol else 0.0
        cum_vol.append(prev_vol + bar.volume)

        prev = self._prev_bar
        extr_now = self._extr_now
        if prev is None:
            self._prev_bar = bar
            if bar.close >= bar.open:
                extr_now[0] = Extremum(bar.time, R1, MAX, bar.high, idx)
            else:
                extr_now[0] = Extremum(bar.time, R1, MIN, bar.low, idx)
            return

        now = extr_now[0]
        assert now is not None

        if now.kind is MAX:
            if bar.high > prev.high:
                extr_now[0] = Extremum(bar.time, R1, MAX, bar.high, idx)
            else:
                self._commit_extr(0, now)
                extr_now[0] = Extremum(bar.time, R1, MIN, bar.low, idx)
        elif bar.low < prev.low:
            extr_now[0] = Extremum(bar.time, R1, MIN, bar.low, idx)
        else:
            self._commit_extr(0, now)
            extr_now[0] = Extremum(bar.time, R1, MAX, bar.high, idx)

        self._prev_bar = bar

    def _commit_extr(self, lvl: int, extr: Extremum) -> None:
        closed = self._extr[lvl]
        if closed:
            self._trends[lvl].append(self._build_trend(closed[-1], extr))
        closed.append(extr)

        if lvl < 4:
            self._push_rn(lvl + 1, extr)

    def _push_rn(self, lvl: int, cur: Extremum) -> None:
        rank = _RANKS[lvl]
        extr_now = self._extr_now
        extr_prev = self._extr_prev
        now = extr_now[lvl]

        if now is None:
            extr_prev[lvl] = cur
            extr_now[lvl] = cur.with_rank(rank)
            return

        if cur.kind is not now.kind:
            extr_prev[lvl] = cur
            return

        if now.kind is MAX:
            if cur.price > now.price:
                extr_now[lvl] = cur.with_rank(rank)
            else:
                prev = extr_prev[lvl]
                assert prev is not None
                self._commit_extr(lvl, now)
                extr_now[lvl] = prev.with_rank(rank)
                extr_prev[lvl] = cur
        elif cur.price < now.price:
            extr_now[lvl] = cur.with_rank(rank)
        else:
            prev = extr_prev[lvl]
            assert prev is not None
            self._commit_extr(lvl, now)
            extr_now[lvl] = prev.with_rank(rank)
            extr_prev[lvl] = cur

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
# Benchmark & Verification against waves_v0.py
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

    print("VERIFICATION: 100% match with reference waves_v0.py!")


def print_result(row: dict[str, object], waves: Waves) -> None:
    print(f"\nBENCH WAVES: {row['comment']}")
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

    print(f"Saved: {RESULT_PATH}")


def _make_row(
    chart: Chart,
    tr: TimeRange,
    load_sec: float,
    calc_sec: float,
    comment: str,
) -> dict[str, object]:
    return {
        "created": Time.now(),
        "symbol": str(chart.symbol),
        "tf": str(chart.tf),
        "begin": tr.begin,
        "end": tr.end,
        "bars": len(chart),
        "load_sec": f"{load_sec:.3f}",
        "calc_sec": f"{calc_sec:.3f}",
        "total_sec": f"{load_sec + calc_sec:.3f}",
        "comment": comment,
    }


def main() -> None:
    t0 = time.perf_counter()
    asset = Asset(SYMBOL)
    tr = TimeRange(Time.from_str(FROM_TIME), Time.from_str(TILL_TIME))
    src_chart = asset.load_chart_range(TF, tr)
    t1 = time.perf_counter()
    load_sec = t1 - t0

    # 1. Прогон на готовом графике
    t2 = time.perf_counter()
    waves_chart = Waves(src_chart)
    t3 = time.perf_counter()

    row_chart = _make_row(
        src_chart, tr, load_sec, t3 - t2, f"{COMMENT}_chart"
    )
    print_result(row_chart, waves_chart)
    save_result(row_chart)
    verify_with_reference(src_chart, waves_chart)

    # 2. Потоковый прогон через chart.add(bar)
    stream_chart = Chart(asset.symbol, TF)
    waves_stream = Waves(stream_chart)
    t4 = time.perf_counter()
    for bar in src_chart.bars:
        stream_chart.add(bar)
    t5 = time.perf_counter()

    row_stream = _make_row(
        stream_chart, tr, load_sec, t5 - t4, f"{COMMENT}_stream"
    )
    print_result(row_stream, waves_stream)
    save_result(row_stream)
    verify_with_reference(stream_chart, waves_stream)


if __name__ == "__main__":
    main()
