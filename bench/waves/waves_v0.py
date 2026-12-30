# ────────────────────────────────────────────────────────────────────────────
#  Alex Avin
#  Эталонный вариант прямого расчета в лоб
# ────────────────────────────────────────────────────────────────────────────

import csv
import time
import uuid
import weakref
from abc import ABC, abstractmethod
from bisect import bisect_left, bisect_right
from collections.abc import Callable, Iterator, Sequence
from enum import IntEnum
from pathlib import Path
from typing import override

import msgspec
import plotly.graph_objects as go
from avin import Asset
from avin.domain.chart.bar import Bar
from avin.domain.chrono.time import Time
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.instrument.instrument_id import Symbol
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.price import Price
from avin.domain.market.price_range import PriceRange

SYMBOL = "BYBIT.PERPETUAL.BTCUSDT"
TF = TimeFrame.M5
FROM_TIME = "2025-01-01 00:00"
TILL_TIME = "2026-01-01 00:00"
COMMENT = "v0"
RESULT_PATH = Path(__file__).parent / "results.csv"


# ----------------------------------------------------------------------------
# Domain models for Waves
# ----------------------------------------------------------------------------


BarCallback = Callable[["Chart", Bar], None]
_WeakBarCallback = weakref.ref[BarCallback]


class Chart:
    def __init__(
        self,
        symbol: Symbol,
        tf: TimeFrame,
        bars: list[Bar] | None = None,
    ) -> None:
        self._symbol = symbol
        self._tf = tf
        self._bars: list[Bar] = bars if bars is not None else []
        self._on_new: list[_WeakBarCallback] = []
        self._on_upd: list[_WeakBarCallback] = []

    def __len__(self) -> int:
        return len(self._bars)

    def __iter__(self) -> Iterator[Bar]:
        return iter(self._bars)

    def __getitem__(self, index: int) -> Bar:
        if index < 0:
            raise IndexError("Chart index must be >= 0")

        return self._bars[-index - 1]

    def __str__(self) -> str:
        return f"Chart {self.ticker} {self.tf}"

    @property
    def symbol(self) -> Symbol:
        return self._symbol

    @property
    def ticker(self) -> Ticker:
        return self._symbol.ticker

    @property
    def tf(self) -> TimeFrame:
        return self._tf

    @property
    def bars(self) -> list[Bar]:
        return self._bars

    @property
    def first(self) -> Bar | None:
        if not self._bars:
            return None

        return self._bars[0]

    @property
    def last(self) -> Bar | None:
        if not self._bars:
            return None

        return self._bars[-1]

    @property
    def last_price(self) -> float | None:
        bar = self.last
        if bar is None:
            return None

        return bar.close

    @property
    def is_empty(self) -> bool:
        return not self._bars

    def select(self, from_t: Time, till_t: Time) -> list[Bar]:
        if from_t > till_t:
            raise ValueError("Chart select from_t > till_t")

        left = bisect_left(self._bars, from_t, key=lambda b: b.time)
        right = bisect_right(self._bars, till_t, key=lambda b: b.time)

        return self._bars[left:right]

    def select_range(self, time_range: TimeRange) -> list[Bar]:
        left = bisect_left(self._bars, time_range.begin, key=lambda b: b.time)
        right = bisect_left(self._bars, time_range.end, key=lambda b: b.time)

        return self._bars[left:right]

    def subscribe(
        self,
        on_new: BarCallback | None = None,
        on_upd: BarCallback | None = None,
    ) -> Callable[[], None]:
        weak_new = _make_weak(on_new) if on_new is not None else None
        weak_upd = _make_weak(on_upd) if on_upd is not None else None

        if weak_new is not None:
            self._on_new.append(weak_new)
        if weak_upd is not None:
            self._on_upd.append(weak_upd)

        def unsubscribe() -> None:
            if weak_new is not None and weak_new in self._on_new:
                self._on_new.remove(weak_new)
            if weak_upd is not None and weak_upd in self._on_upd:
                self._on_upd.remove(weak_upd)

        return unsubscribe

    def clear_subscribers(self) -> None:
        self._on_new.clear()
        self._on_upd.clear()

    def add(self, bar: Bar) -> None:
        # 1. График пустой — добавляем первый бар.
        if not self._bars:
            self._bars.append(bar)
            self._notify_new(bar)
            return

        last_bar = self._bars[-1]

        # 2. Самый частый случай — обновление текущего последнего бара.
        if bar.time == last_bar.time:
            self._bars[-1] = bar
            self._notify_upd(bar)
            return

        # 3. Новый правый бар — добавляем в конец.
        if bar.time > last_bar.time:
            self._bars.append(bar)
            self._notify_new(bar)
            return

        # 4. Редкий случай — бар из прошлого: ищем позицию через bisect.
        index = bisect_left(self._bars, bar.time, key=lambda b: b.time)
        if self._bars[index].time == bar.time:
            if self._bars[index] == bar:
                return
            self._bars[index] = bar
            self._notify_upd(bar)
            return

        # 5. Бара с таким timestamp нет — вставляем в историю.
        self._bars.insert(index, bar)
        self._notify_upd(bar)

    def _notify_new(self, bar: Bar) -> None:
        if not self._on_new:
            return

        alive: list[_WeakBarCallback] = []
        for weak_cb in self._on_new:
            callback = weak_cb()
            if callback is not None:
                alive.append(weak_cb)
                callback(self, bar)

        self._on_new = alive

    def _notify_upd(self, bar: Bar) -> None:
        if not self._on_upd:
            return

        alive: list[_WeakBarCallback] = []
        for weak_cb in self._on_upd:
            callback = weak_cb()
            if callback is not None:
                alive.append(weak_cb)
                callback(self, bar)

        self._on_upd = alive


def _make_weak(callback: BarCallback) -> _WeakBarCallback:
    if hasattr(callback, "__self__"):
        return weakref.WeakMethod(callback)  # type: ignore[arg-type]

    return weakref.ref(callback)


class BaseIndicator(ABC):
    @abstractmethod
    def __init__(self, name: str) -> None:
        self._id = str(uuid.uuid4())
        self._name = name
        self._unsubscribers: list[Callable[[], None]] = []

    def __str__(self) -> str:
        return self._name

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    def watch(
        self,
        chart: Chart,
        on_new: BarCallback | None = None,
        on_upd: BarCallback | None = None,
    ) -> None:
        unsub = chart.subscribe(on_new=on_new, on_upd=on_upd)
        self._unsubscribers.append(unsub)

    def detach(self) -> None:
        for unsub in self._unsubscribers:
            unsub()
        self._unsubscribers.clear()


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
        return Extremum(t=self.t, rank=rank, kind=self.kind, price=self.price)


class Trend(msgspec.Struct, frozen=True):
    begin: Extremum
    end: Extremum
    length: int
    vol: float
    kind: TrendKind

    @classmethod
    def from_bars(
        cls, e1: Extremum, e2: Extremum, bars: Sequence[Bar]
    ) -> Trend:
        vol = sum(b.volume for b in bars)
        kind = TrendKind.BULL if e1.price < e2.price else TrendKind.BEAR
        return cls(
            begin=e1,
            end=e2,
            length=len(bars),
            vol=vol,
            kind=kind,
        )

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
# Waves indicator
# ----------------------------------------------------------------------------


class Waves(BaseIndicator):
    def __init__(self, chart: Chart) -> None:
        super().__init__("Waves")
        self._chart = chart

        self._extr: dict[Rank, list[Extremum]] = {r: [] for r in Rank}
        self._extr_now: dict[Rank, Extremum | None] = {r: None for r in Rank}
        self._trends: dict[Rank, list[Trend]] = {r: [] for r in Rank}
        self._trend_now: dict[Rank, Trend | None] = {r: None for r in Rank}

        self._recalc()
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
        self._recalc()

    def _recalc(self) -> None:
        for r in Rank:
            self._extr[r].clear()
            self._extr_now[r] = None
            self._trends[r].clear()
            self._trend_now[r] = None

        self._calc_r1()
        for r in (R2, R3, R4, R5):
            self._calc_rn(r)

        for r in Rank:
            self._calc_trends(r)

    def _calc_r1(self) -> None:
        bars = self._chart.bars
        if len(bars) < 2:
            return

        prev = bars[0]
        if prev.is_bull:
            now = Extremum(prev.time, R1, MAX, prev.high)
        else:
            now = Extremum(prev.time, R1, MIN, prev.low)

        result: list[Extremum] = []
        for cur in bars[1:]:
            if now.is_max:
                if cur.high > prev.high:
                    now = Extremum(cur.time, R1, MAX, cur.high)
                else:
                    result.append(now)
                    now = Extremum(cur.time, R1, MIN, cur.low)
            else:
                if cur.low < prev.low:
                    now = Extremum(cur.time, R1, MIN, cur.low)
                else:
                    result.append(now)
                    now = Extremum(cur.time, R1, MAX, cur.high)
            prev = cur

        self._extr[R1] = result
        self._extr_now[R1] = now

    def _calc_rn(self, rank: Rank) -> None:
        prev_rank = rank.prev()
        if prev_rank is None:
            return

        src = self._extr[prev_rank]
        if not src:
            return

        now = src[0]
        prev = src[0]
        result: list[Extremum] = []

        for cur in src[1:]:
            if cur.kind is not now.kind:
                prev = cur
                continue

            if now.is_max:
                if cur.price > now.price:
                    now = cur
                else:
                    result.append(now.with_rank(rank))
                    now = prev
                    prev = cur
            else:
                if cur.price < now.price:
                    now = cur
                else:
                    result.append(now.with_rank(rank))
                    now = prev
                    prev = cur

        self._extr[rank] = result
        self._extr_now[rank] = now.with_rank(rank)

    def _calc_trends(self, rank: Rank) -> None:
        extrs = self._extr[rank]
        if len(extrs) < 2:
            if len(extrs) == 1 and self._extr_now[rank] is not None:
                e1 = extrs[0]
                e2 = self._extr_now[rank]
                assert e2 is not None
                self._trend_now[rank] = self._build_trend(e1, e2)
            return

        trends: list[Trend] = []
        for i in range(1, len(extrs)):
            trends.append(self._build_trend(extrs[i - 1], extrs[i]))

        self._trends[rank] = trends

        now_extr = self._extr_now[rank]
        if now_extr is not None:
            self._trend_now[rank] = self._build_trend(extrs[-1], now_extr)

    def _build_trend(self, e1: Extremum, e2: Extremum) -> Trend:
        bars = self._chart.select(e1.t, e2.t)
        return Trend.from_bars(e1, e2, bars)


# ----------------------------------------------------------------------------
# Plotly visualization
# ----------------------------------------------------------------------------

# color, width, marker_size
RANK_STYLES: dict[Rank, tuple[str, float, int]] = {
    R1: ("#AAAAAA", 1.0, 4),
    R2: ("#658594", 1.5, 5),
    R3: ("#7E9CD8", 2.0, 6),
    R4: ("#957FB8", 2.8, 7),
    R5: ("#DCA561", 3.5, 8),
}


def build_figure(chart: Chart, waves: Waves) -> go.Figure:
    bars = chart.bars

    fig = go.Figure()
    fig.add_trace(
        go.Ohlc(
            x=[b.time.dt() for b in bars],
            open=[b.open for b in bars],
            high=[b.high for b in bars],
            low=[b.low for b in bars],
            close=[b.close for b in bars],
            name=str(chart.ticker),
            increasing_line_color="#26a69a",
            decreasing_line_color="#ef5350",
            line={"width": 1},
        )
    )

    for rank in Rank:
        extrs = list(waves.extremums(rank))
        now_extr = waves.extr(rank, 0)
        if now_extr is not None:
            extrs.append(now_extr)

        if not extrs:
            continue

        color, width, marker_size = RANK_STYLES[rank]
        visible: bool | str = (
            True if rank in (R2, R3, R4, R5) else "legendonly"
        )

        fig.add_trace(
            go.Scatter(
                x=[e.t.dt() for e in extrs],
                y=[e.price for e in extrs],
                mode="lines+markers",
                name=f"Waves {rank} ({len(extrs)})",
                line={"color": color, "width": width},
                marker={"size": marker_size, "color": color},
                visible=visible,
            )
        )

    fig.update_layout(
        title=f"{chart.symbol} — {chart.tf} ({len(chart)} bars)",
        template="plotly_dark",
        xaxis_rangeslider_visible=False,
        hovermode="x unified",
        legend={"orientation": "h", "y": 1.02, "x": 0.0},
        margin={"l": 50, "r": 20, "t": 60, "b": 40},
    )
    return fig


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
    chart = asset.load_chart_range(TF, tr)
    t1 = time.perf_counter()

    waves = Waves(chart)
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

    # fig = build_figure(chart, waves)
    # fig.show()


if __name__ == "__main__":
    main()
