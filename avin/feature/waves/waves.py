# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

"""
Количественный трейдинг (Quantitative Finance)
Волновая теорию (Эллиотт / Нили / Вайкофф)
Фрактальная геометрия рынков (Мандельброт)

Идеи дополнительных статистических и структурных метрик для Waves:

1. Отношение импульса к откату внутри тренда
   (Impulse / Pullback Ratio и Net Efficiency)
   Когда тренд состоит из нескольких внутренних волн (waves >= 2,
   например: импульс 1 -> откат 1 -> импульс 2), из sub_trends(t)
   мгновенно считаются:
   - Коэффициент затухания импульсов (Impulse Decay): отношение
     амплитуды (и скорости!) 2-го импульса к 1-му, 3-го к 2-му
     (imp_2 / imp_1). Если imp_3 < imp_2 и speed_3 < speed_2 при
     waves >= 3 - это математическая дивергенция силы тренда
     (тренд выдыхается, вероятность разворота резко растет).
   - Глубина внутренних откатов (Retracement Depth):
     pullback_amp / prev_impulse_amp (0.382, 0.5, 0.618, > 0.786).
     В сильном тренде откаты мелкие (< 0.38), а как только внутренний
     откат пробивает 0.62 - 0.75 предыдущего импульса - структура
     тренда сломана.
   - Коэффициент эффективности / прямолинейности тренда (Efficiency
     Ratio Кауфмана):
     ER = amp(T) / sum(amp(st) for st in sub_trends(T))
     Показывает, сколько пути цена прошла "по делу" против общей пилы
     внутри тренда (1.0 - идеальная стрела без откатов, 0.2 - пила).

2. Объёмно-скоростные аномалии конца волны
   (Climax / Exhaustion и Effort vs Result Вайкоффа)
   В методе Вайкоффа есть закон "Усилие против Результата":
   - Удельная плотность объёма (Volume / Turnover per 1% move):
     effort = val / amp_p
     Если в конце тренда (waves >= 3) последняя внутренняя волна
     показала огромный денежный оборот val (XL), но крошечную
     амплитуду amp (XS/S) - это классическая кульминация покупок
     или продаж (Buying/Selling Climax): в движение влили гигантский
     объём, но цену сдвинуть уже не смогли (встретили лимитную стену
     крупного игрока).
   - Перекос объёма импульсов против откатов (Impulse vs Pullback
     Volume): в здоровом тренде объём на импульсных коленах в 2-3
     раза выше, чем на откатных. Если на откате объём превысил объём
     импульса - готовься к смене тренда.

3. Временная симметрия и "усталость" по времени
   (Time Exhaustion и Duration Ratio)
   К длительности в барах (len) добавляются две точные метрики:
   - Отношение времени отката ко времени импульса (Time Ratio):
     если импульс рос 10 баров, а откат тянется уже 25 баров и не
     может обновить хай - тренд захлебнулся по времени.
   - Условная вероятность разворота в зависимости от уже прожитого
     времени (Hazard Rate / интенсивность отказов): в отличие от
     обычной CCDF (которая смотрит от начала волны), Hazard Rate
     отвечает на вопрос в лайве: "волна уже длится 40 баров (или
     прошла 2.5%) - какова вероятность, что она развернётся прямо на
     следующих 5 барах?". После определённого возраста волна
     "умирает" почти гарантированно.

4. Фрактальная согласованность рангов
   (Multi-Rank Alignment / Fractal Resonance)
   У нас 5 вложенных рангов R0..R4. Самые мощные движения возникают,
   когда одновременно в одной точке (или в пределах 1-2 баров)
   сошлись экстремумы нескольких рангов (R1 + R2 + R3), или когда R2
   находится в фазе waves == 1 (начало нового импульса) в ту же
   сторону, куда смотрят R3 и R4.
   Матрица состояний (kind_R1, kind_R2, kind_R3, kind_R4) ->
   распределение амплитуды даёт мощнейший фильтр синфазности.

5. Взаимное расположение экстремумов
   (ZigZag Geometry / Higher Highs & Lower Lows и MFE / MAE)
   - Пробой или недобой предыдущего одноимённого экстремума
     (Breakout vs Failure Swing): завершённый тренд T[i-1] пробил
     прошлый пик T[i-3] (обновил структуру) или не дотянул до него
     (двойная вершина / сужение диапазона)? Распределение следующего
     тренда T[i] после пробоя и после недобоя радикально отличается.
   - MFE и MAE (Maximum Favorable / Adverse Excursion): важно знать не
     только итоговую амплитуду тренда amp, но и какой максимальный
     откат против позиции (MAE) случается внутри тренда до того, как
     он достигнет цели (MFE) - это напрямую задаёт математически
     обоснованный стоп-лосс (например, 90-й перцентиль MAE).
"""

from bisect import bisect_left
from collections.abc import Sequence
from typing import Literal

import msgspec

from avin.core.id import Id
from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.feature.factory import ChartIndicatorFactory
from avin.domain.feature.kind import IndicatorKind
from avin.domain.feature.protocol import ChartIndicator
from avin.feature.waves.extremum import Extr
from avin.feature.waves.extremum_kind import ExtremumKind
from avin.feature.waves.rank import Rank
from avin.feature.waves.trend import Trend
from avin.feature.waves.trend_kind import TrendKind

R0, R1, R2, R3, R4 = Rank.R0, Rank.R1, Rank.R2, Rank.R3, Rank.R4
MIN, MAX = ExtremumKind.MIN, ExtremumKind.MAX


class WavesFactory(msgspec.Struct, frozen=True):
    def create(self, chart: Chart) -> ChartIndicator:
        return Waves(chart)


class WavesMeta(msgspec.Struct, frozen=True):
    name: str = "Waves"
    kind: Literal[IndicatorKind.CHART] = IndicatorKind.CHART
    factory: ChartIndicatorFactory = WavesFactory()


class Waves:
    def __init__(self, chart: Chart) -> None:
        self._id = Id.new()
        self._meta = WavesMeta()

        self._prev_bar: Bar | None = None
        self._bar_idx: int = -1
        self._cum_vol: list[float] = []
        self._cum_val: list[float] = []

        self._extr: list[list[Extr]] = [[] for _ in range(5)]
        self._extr_prev: list[Extr | None] = [None] * 5

        self._recalculate(chart)
        chart.add_indicator(
            self,
            on_new=self._on_new_bar,
            on_backfill=self._on_backfill,
        )

    def __str__(self) -> str:
        return self._meta.name

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Waves):
            return NotImplemented

        return self._id == other._id

    def __hash__(self) -> int:
        return hash(self._id)

    @property
    def id(self) -> Id:
        return self._id

    @property
    def name(self) -> str:
        return self._meta.name

    @property
    def meta(self) -> WavesMeta:
        return self._meta

    def extr(self, rank: Rank, n: int = 0) -> Extr | None:
        items = self._extr[rank]
        if n < 0 or n >= len(items):
            return None

        return items[-n - 1]

    def trend(self, rank: Rank, n: int = 0) -> Trend | None:
        extrs = self._extr[rank]
        if n < 0 or n + 1 >= len(extrs):
            return None

        return self._build_trend(extrs[-n - 2], extrs[-n - 1])

    def extrs(self, rank: Rank) -> list[Extr]:
        return self._extr[rank][:-1]

    def trends(self, rank: Rank) -> list[Trend]:
        extrs = self._extr[rank]
        closed_count = len(extrs) - 1
        if closed_count < 2:
            return []

        build = self._build_trend
        return [build(extrs[i - 1], extrs[i]) for i in range(1, closed_count)]

    def sub_trends(self, t: Trend) -> list[Trend]:
        sub_rank = t.rank.prev()
        if sub_rank is None:
            raise ValueError("R0 trend has no child trends")

        extrs = self._extr[sub_rank]
        i_begin = bisect_left(extrs, t.begin.idx, key=lambda e: e.idx)
        i_end = bisect_left(extrs, t.end.idx, key=lambda e: e.idx)

        return [
            self._build_trend(extrs[i - 1], extrs[i])
            for i in range(i_begin + 1, i_end + 1)
        ]

    def waves(self, t: Trend) -> int:
        sub_rank = t.rank.prev()
        if sub_rank is None:
            raise ValueError("R0 trend has no sub-moves")

        extrs = self._extr[sub_rank]
        i_begin = bisect_left(extrs, t.begin.idx, key=lambda e: e.idx)
        i_end = bisect_left(extrs, t.end.idx, key=lambda e: e.idx)

        return (i_end - i_begin + 1) // 2

    def _recalculate(self, chart: Chart) -> None:
        self._prev_bar = None
        self._bar_idx = -1
        self._cum_vol.clear()
        self._cum_val.clear()
        self._extr = [[] for _ in range(5)]
        self._extr_prev = [None] * 5

        for bar in chart.bars:
            self._push_bar(bar)

    def _push_bar(self, bar: Bar) -> None:
        self._bar_idx += 1
        idx = self._bar_idx

        cum_vol = self._cum_vol
        prev_vol = cum_vol[-1] if cum_vol else 0.0
        cum_vol.append(prev_vol + bar.volume)

        cum_val = self._cum_val
        prev_val = cum_val[-1] if cum_val else 0.0
        cum_val.append(prev_val + bar.volume * bar.close)

        prev = self._prev_bar
        extrs = self._extr[0]
        if prev is None:
            self._prev_bar = bar
            if bar.close >= bar.open:
                extrs.append(Extr(bar.time, R0, MAX, bar.high, idx))
            else:
                extrs.append(Extr(bar.time, R0, MIN, bar.low, idx))
            return

        now = extrs[-1]
        if now.kind is MAX:
            if bar.high > prev.high:
                extrs[-1] = Extr(bar.time, R0, MAX, bar.high, idx)
            else:
                self._commit_extr(
                    0, now, Extr(bar.time, R0, MIN, bar.low, idx)
                )
        elif bar.low < prev.low:
            extrs[-1] = Extr(bar.time, R0, MIN, bar.low, idx)
        else:
            self._commit_extr(0, now, Extr(bar.time, R0, MAX, bar.high, idx))

        self._prev_bar = bar

    def _commit_extr(
        self, lvl: int, closed_extr: Extr, next_extr: Extr
    ) -> None:
        self._extr[lvl].append(next_extr)

        if lvl < 4:
            self._push_extr_rn(lvl + 1, closed_extr)

    def _push_extr_rn(self, lvl: int, cur: Extr) -> None:
        rank = _RANKS[lvl]
        extrs = self._extr[lvl]
        extr_prev = self._extr_prev

        if not extrs:
            extr_prev[lvl] = cur
            extrs.append(cur.with_rank(rank))
            return

        now = extrs[-1]
        if cur.kind is not now.kind:
            extr_prev[lvl] = cur
            return

        if now.kind is MAX:
            if cur.price > now.price:
                extrs[-1] = cur.with_rank(rank)
            else:
                prev = extr_prev[lvl]
                assert prev is not None
                self._commit_extr(lvl, now, prev.with_rank(rank))
                extr_prev[lvl] = cur
        elif cur.price < now.price:
            extrs[-1] = cur.with_rank(rank)
        else:
            prev = extr_prev[lvl]
            assert prev is not None
            self._commit_extr(lvl, now, prev.with_rank(rank))
            extr_prev[lvl] = cur

    def _build_trend(self, e1: Extr, e2: Extr) -> Trend:
        length = e2.idx - e1.idx + 1
        vol = self._cum_vol[e2.idx] - (
            self._cum_vol[e1.idx - 1] if e1.idx > 0 else 0.0
        )
        val = self._cum_val[e2.idx] - (
            self._cum_val[e1.idx - 1] if e1.idx > 0 else 0.0
        )
        kind = TrendKind.BULL if e1.price < e2.price else TrendKind.BEAR

        return Trend(
            begin=e1,
            end=e2,
            length=length,
            vol=vol,
            val=val,
            kind=kind,
        )

    def _on_new_bar(self, chart: Chart, bar: Bar) -> None:
        self._push_bar(bar)

    def _on_backfill(self, chart: Chart, bars: Sequence[Bar]) -> None:
        self._recalculate(chart)


_RANKS: tuple[Rank, ...] = (R0, R1, R2, R3, R4)
