# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum
import weakref
from bisect import bisect_left, bisect_right
from collections.abc import Callable, Iterator
from types import MethodType
from typing import Any, overload

from avin.core.id import Id
from avin.domain.chart.bar import Bar
from avin.domain.chrono.time import Time
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.feature.protocol import ChartIndicator
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker

BarCallback = Callable[["Chart", Bar], None]
BackfillCallback = Callable[["Chart", list[Bar]], None]


class BarAddResult(enum.IntEnum):
    IGNORED = 0
    NEW = 1
    UPDATED = 2


class Chart:
    def __init__(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        bars: list[Bar] | None = None,
    ) -> None:
        self._iid = iid
        self._tf = tf
        self._bars: list[Bar] = bars if bars is not None else []

        self._indicators: weakref.WeakKeyDictionary[
            ChartIndicator, _IndicatorHooks
        ] = weakref.WeakKeyDictionary()
        self._new_hooks: tuple[_WeakBarCallback, ...] = ()
        self._upd_hooks: tuple[_WeakBarCallback, ...] = ()
        self._bf_hooks: tuple[_WeakBackfillCallback, ...] = ()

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
    def iid(self) -> InstrumentId:
        return self._iid

    @property
    def ticker(self) -> Ticker:
        return self._iid.ticker

    @property
    def tf(self) -> TimeFrame:
        return self._tf

    @property
    def bars(self) -> tuple[Bar, ...]:
        return tuple(self._bars)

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

    @property
    def indicators(self) -> list[ChartIndicator]:
        return list(self._indicators.keys())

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

    def add(self, bar: Bar) -> BarAddResult:
        # 1. График пустой — добавляем первый бар.
        if not self._bars:
            self._bars.append(bar)
            self._notify_new(bar)
            return BarAddResult.NEW

        last_bar = self._bars[-1]

        # 2. Самый частый случай — обновление текущего последнего бара.
        if bar.time == last_bar.time:
            self._bars[-1] = bar
            self._notify_upd(bar)
            return BarAddResult.UPDATED

        # 3. Новый правый бар — добавляем в конец.
        if bar.time > last_bar.time:
            self._bars.append(bar)
            self._notify_new(bar)
            return BarAddResult.NEW

        # 4. Редкий случай — бар из прошлого: ищем позицию через bisect.
        index = bisect_left(self._bars, bar.time, key=lambda b: b.time)
        if self._bars[index].time == bar.time:
            if self._bars[index] == bar:
                return BarAddResult.IGNORED
            self._bars[index] = bar
            self._notify_upd(bar)
            return BarAddResult.UPDATED

        # 5. Бара с таким timestamp нет — вставляем в историю.
        self._bars.insert(index, bar)
        self._notify_upd(bar)
        return BarAddResult.UPDATED

    def backfill(self, bars: list[Bar]) -> list[Bar]:
        if not bars:
            return []

        if not self._bars:
            self._bars = bars
            self._notify_backfill(bars)
            return bars

        first_t = self._bars[0].time
        if bars[-1].time < first_t:
            self._bars = [*bars, *self._bars]
            self._notify_backfill(bars)
            return bars

        cut = bisect_left(bars, first_t, key=lambda b: b.time)
        added = list(bars[:cut])
        if not added:
            return []

        self._bars = [*added, *self._bars]
        self._notify_backfill(added)
        return added

    def add_indicator(
        self,
        indicator: ChartIndicator,
        *,
        on_new: BarCallback | None = None,
        on_upd: BarCallback | None = None,
        on_backfill: BackfillCallback | None = None,
    ) -> None:
        if indicator in self._indicators:
            raise ValueError(
                f"Indicator '{indicator.id}' already attached to {self}"
            )

        self._indicators[indicator] = (
            _make_weak(on_new) if on_new is not None else None,
            _make_weak(on_upd) if on_upd is not None else None,
            _make_weak(on_backfill) if on_backfill is not None else None,
        )
        self._rebuild_hooks()

    def remove_indicator(self, indicator_id: Id) -> None:
        for ind in list(self._indicators.keys()):
            if ind.id == indicator_id:
                del self._indicators[ind]
                self._rebuild_hooks()
                return

    def clear_indicators(self) -> None:
        self._indicators.clear()
        self._rebuild_hooks()

    def _notify_new(self, bar: Bar) -> None:
        for weak_new in self._new_hooks:
            callback = weak_new()
            if callback is not None:
                callback(self, bar)

    def _notify_upd(self, bar: Bar) -> None:
        for weak_upd in self._upd_hooks:
            callback = weak_upd()
            if callback is not None:
                callback(self, bar)

    def _notify_backfill(self, bars: list[Bar]) -> None:
        for weak_bf in self._bf_hooks:
            callback = weak_bf()
            if callback is not None:
                callback(self, bars)

    def _rebuild_hooks(self) -> None:
        new_hooks: list[_WeakBarCallback] = []
        upd_hooks: list[_WeakBarCallback] = []
        bf_hooks: list[_WeakBackfillCallback] = []

        for weak_new, weak_upd, weak_bf in self._indicators.values():
            if weak_new is not None:
                new_hooks.append(weak_new)
            if weak_upd is not None:
                upd_hooks.append(weak_upd)
            if weak_bf is not None:
                bf_hooks.append(weak_bf)

        self._new_hooks = tuple(new_hooks)
        self._upd_hooks = tuple(upd_hooks)
        self._bf_hooks = tuple(bf_hooks)


type _Callback = BarCallback | BackfillCallback


@overload
def _make_weak(callback: BarCallback) -> _WeakBarCallback: ...


@overload
def _make_weak(callback: BackfillCallback) -> _WeakBackfillCallback: ...


def _make_weak(callback: _Callback) -> weakref.ref[Any]:
    match callback:
        case MethodType():  # pyright: ignore
            return weakref.WeakMethod(callback)
        case _:
            return weakref.ref(callback)


type _WeakBarCallback = weakref.ref[BarCallback]
type _WeakBackfillCallback = weakref.ref[BackfillCallback]
type _IndicatorHooks = tuple[
    _WeakBarCallback | None,
    _WeakBarCallback | None,
    _WeakBackfillCallback | None,
]
