# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import gc
from collections.abc import Sequence

import pytest
from avin.core.id import Id
from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import BarAddResult, Chart
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from tests._factories.instrument import make_symbol
from tests._factories.market import make_bar, make_chart
from tests._factories.time import make_time


class _DummyIndicator:
    def __init__(self, name: str = "Dummy") -> None:
        self._id = Id.new()
        self._name = name
        self.new_bars: list[Bar] = []
        self.upd_bars: list[Bar] = []
        self.backfilled: list[list[Bar]] = []

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, _DummyIndicator):
            return NotImplemented

        return self._id == other._id

    def __hash__(self) -> int:
        return hash(self._id)

    @property
    def id(self) -> Id:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    def on_new(self, chart: Chart, bar: Bar) -> None:
        self.new_bars.append(bar)

    def on_upd(self, chart: Chart, bar: Bar) -> None:
        self.upd_bars.append(bar)

    def on_backfill(self, chart: Chart, bars: Sequence[Bar]) -> None:
        self.backfilled.append(list(bars))


def test_empty_chart_initialization_and_properties() -> None:
    symbol = make_symbol("MOEX.SHARE.SBER")
    chart = Chart(symbol=symbol, tf=TimeFrame.H1)

    assert chart.symbol == symbol
    assert chart.ticker == symbol.ticker
    assert chart.tf is TimeFrame.H1
    assert chart.bars == []
    assert len(chart) == 0
    assert chart.is_empty is True
    assert chart.first is None
    assert chart.last is None
    assert chart.last_price is None
    assert chart.indicators == []
    assert str(chart) == "Chart SBER 1H"
    assert list(chart) == []


def test_chart_with_initial_bars_and_indexing() -> None:
    b1 = make_bar("2026-01-01 10:00", o=100.0, c=100.0)
    b2 = make_bar("2026-01-01 11:00", o=105.0, c=105.0)
    b3 = make_bar("2026-01-01 12:00", o=110.0, c=110.0)

    chart = make_chart([b1, b2, b3], symbol="BYBIT.PERPETUAL.BTCUSDT")

    assert len(chart) == 3
    assert chart.is_empty is False
    assert chart.first == b1
    assert chart.last == b3
    assert chart.last_price == 110.0
    assert chart[0] == b3
    assert chart[1] == b2
    assert chart[2] == b1
    assert list(chart) == [b1, b2, b3]

    with pytest.raises(IndexError):
        _ = chart[-1]


def test_add_all_scenarios() -> None:
    chart = make_chart(symbol="MOEX.SHARE.SBER")

    b_10 = make_bar("2026-01-01 10:00", o=100.0, c=100.0)
    b_12 = make_bar("2026-01-01 12:00", o=120.0, c=120.0)
    b_12_updated = make_bar("2026-01-01 12:00", o=120.0, c=125.0)
    b_10_updated = make_bar("2026-01-01 10:00", o=100.0, c=101.0)
    b_11 = make_bar("2026-01-01 11:00", o=110.0, c=110.0)
    b_09 = make_bar("2026-01-01 09:00", o=90.0, c=90.0)

    # 1. Вставка в пустой график
    assert chart.add(b_10) is BarAddResult.NEW
    assert chart.bars == [b_10]

    # 2. Добавление более нового бара в конец
    assert chart.add(b_12) is BarAddResult.NEW
    assert chart.bars == [b_10, b_12]

    # 3. Обновление текущего последнего бара
    assert chart.add(b_12_updated) is BarAddResult.UPDATED
    assert chart.bars == [b_10, b_12_updated]
    assert chart.last_price == 125.0

    # 4. Обновление исторического бара из прошлого
    assert chart.add(b_10_updated) is BarAddResult.UPDATED
    assert chart.bars == [b_10_updated, b_12_updated]

    # 5. Повторный идентичный исторический бар игнорируется
    assert chart.add(b_10_updated) is BarAddResult.IGNORED

    # 6. Вставка пропущенного бара в середину и в начало
    assert chart.add(b_11) is BarAddResult.UPDATED
    assert chart.add(b_09) is BarAddResult.UPDATED
    assert chart.bars == [b_09, b_10_updated, b_11, b_12_updated]


def test_select_and_select_range() -> None:
    b1 = make_bar("2026-01-01 10:00", c=100.0)
    b2 = make_bar("2026-01-01 11:00", c=110.0)
    b3 = make_bar("2026-01-01 12:00", c=120.0)
    b4 = make_bar("2026-01-01 13:00", c=130.0)
    chart = make_chart([b1, b2, b3, b4], symbol="MOEX.SHARE.SBER")

    selected = chart.select(
        make_time("2026-01-01 11:00"),
        make_time("2026-01-01 12:00"),
    )
    assert selected == [b2, b3]

    tr = TimeRange(
        make_time("2026-01-01 11:00"),
        make_time("2026-01-01 13:00"),
    )
    assert chart.select_range(tr) == [b2, b3]

    with pytest.raises(ValueError, match="Chart select from_t > till_t"):
        chart.select(
            make_time("2026-01-01 12:00"),
            make_time("2026-01-01 10:00"),
        )


def test_backfill_and_notifications() -> None:
    b3 = make_bar("2026-01-01 12:00", c=120.0)
    b4 = make_bar("2026-01-01 13:00", c=130.0)
    chart = make_chart([b3, b4], symbol="MOEX.SHARE.SBER")

    ind = _DummyIndicator()
    chart.add_indicator(ind, on_backfill=ind.on_backfill)  # type: ignore

    chart.backfill([])
    assert chart.bars == [b3, b4]
    assert ind.backfilled == []

    b1 = make_bar("2026-01-01 10:00", c=100.0)
    b2 = make_bar("2026-01-01 11:00", c=110.0)
    chart.backfill([b1, b2])

    assert chart.bars == [b1, b2, b3, b4]
    assert ind.backfilled == [[b1, b2]]

    with pytest.raises(ValueError, match="Backfill bars must precede"):
        chart.backfill([make_bar("2026-01-01 12:00", c=99.0)])


def test_indicator_notifications_plain_functions_and_remove() -> None:
    chart = make_chart(symbol="MOEX.SHARE.SBER")
    ind = _DummyIndicator()
    plain_calls: list[Bar] = []

    def on_plain_new(_chart: Chart, bar: Bar) -> None:
        plain_calls.append(bar)

    chart.add_indicator(ind, on_new=on_plain_new, on_upd=ind.on_upd)  # type: ignore
    assert chart.indicators == [ind]

    with pytest.raises(ValueError, match="already attached"):
        chart.add_indicator(ind, on_new=ind.on_new)  # type: ignore

    b1 = make_bar("2026-01-01 10:00", c=100.0)
    b1_upd = make_bar("2026-01-01 10:00", c=102.0)
    b2 = make_bar("2026-01-01 11:00", c=105.0)

    chart.add(b1)
    chart.add(b1_upd)
    chart.add(b2)
    chart.add(make_bar("2026-01-01 10:00", c=102.0))

    assert plain_calls == [b1, b2]
    assert ind.upd_bars == [b1_upd]

    # Удаление несуществующего индикатора — no-op
    chart.remove_indicator(Id.new())
    assert chart.indicators == [ind]

    # Удаление индикатора по id
    chart.remove_indicator(ind.id)
    assert chart.indicators == []

    chart.add(make_bar("2026-01-01 12:00", c=110.0))
    assert len(plain_calls) == 2


def test_weak_indicators_cleanup_and_clear() -> None:
    chart = make_chart(symbol="MOEX.SHARE.SBER")
    ind: _DummyIndicator | None = _DummyIndicator()
    chart.add_indicator(ind, on_new=ind.on_new, on_upd=ind.on_upd)  # type: ignore

    chart.add(make_bar("2026-01-01 10:00", c=100.0))
    assert len(ind.new_bars) == 1

    ind = None
    gc.collect()

    assert chart.indicators == []
    chart.add(make_bar("2026-01-01 11:00", c=105.0))
    chart.add(make_bar("2026-01-01 11:00", c=106.0))

    alive_ind = _DummyIndicator()
    chart.add_indicator(
        alive_ind,  # type: ignore
        on_new=alive_ind.on_new,
        on_upd=alive_ind.on_upd,
    )
    chart.clear_indicators()
    assert chart.indicators == []

    chart.add(make_bar("2026-01-01 12:00", c=110.0))
    assert alive_ind.new_bars == []
