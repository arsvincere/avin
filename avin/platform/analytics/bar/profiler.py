# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

"""
Идеи дополнительных статистических и структурных метрик для баров
(BarFeat / BarProfiler):

1. Положение закрытия внутри диапазона (IBS / CLV)
   Формула: (close - low) / (high - low) (от 0.0 до 1.0).
   - upper и lower по отдельности не показывают, где именно закрылся
     бар относительно всего хода (IBS = 0.98 - закрытие в самый хай,
     IBS = 0.02 - в самый лой).
   - В количественном трейдинге IBS (Internal Bar Strength) - один из
     сильнейших фильтров возврата к среднему на дневках и часовиках:
     после бара с XXL диапазоном и IBS < 0.1 вероятность отскока на
     следующем баре статистически перекошена.

2. КПД свечи (EFF / Body-to-Range Ratio)
   Формула: abs(close - open) / (high - low) (от 0.0 до 1.0).
   - Два бара с одинаковым range = XXL ведут себя по-разному: при
     EFF = 0.92 это чистый импульс без теней, при EFF = 0.08 - вертолёт
     с борьбой и выносом стопов в обе стороны.
   - Для паттерн-матчинга на старших ТФ фильтр "два бара подряд с
     range >= XL и eff >= 0.75" отсекает пилу точнее, чем размер тела.

3. Плотность объёма / Цена сдвига (IMPACT / EFFORT)
   Формула: val / range (оборот в деньгах на 1% хода цены) или
   обратная величина range / val (мера неликвидности Амихуда).
   - Прямая реализация закона Вайкоффа "усилие против результата" на
     уровне одного бара:
     * val = XXL и range = XS (IMPACT = XXL) - в бар влили гигантский
       объём, но цену не сдвинули (лимитная стена, айсберг, поглощение).
     * range = XXL и val = XS (IMPACT = XXS) - цену протащили на пустом
       стакане (сквиз / вынос стопов на тонком рынке).

4. Профиль по времени суток (Time-of-Day / Сессионная сезонность)
   - Для таймфреймов 1M, 5M, 15M, 1H распределение range и val не
     стационарно внутри суток: свеча 5M в 0.35% ночью - выброс XXL,
     а на открытии американской сессии - обычный средний шум M.
   - Разбивка SzBins по часу суток (24 бакета hour = 0..23) позволяет
     отличать реальную ночную аномалию от планового открытия сессии.

5. Гэп открытия и истинный диапазон (GAP и TRUE_RANGE)
   Формула: gap = (open - prev_close) / prev_close * 100.
   - На фондовом рынке (MOEX, акции США) и после выходных обычный
     high - low теряет ход между закрытием прошлого бара и открытием
     текущего. Отдельный BarFeat.GAP сразу ловит аномальные утренние
     гэпы (XXL), которые торгуются по своим вероятностям.
"""

import logging
from collections.abc import Sequence
from functools import lru_cache

import msgspec
import polars as pl
from avin.core.file import FileFormat
from avin.domain.asset.any import AnyAsset
from avin.domain.chart.bar import Bar
from avin.domain.chrono.time import Time
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.data.market_data import MarketData
from avin.platform.analytics.bar.stat import BarFeat, BarStat, BarSummary
from avin.platform.analytics.dist import Dist
from avin.platform.analytics.size import Size, SizeBreaks
from avin.platform.analytics.sz import Sz, SzBreaks
from avin.service.facade import Service

log = logging.getLogger(__name__)


class BarProfiler:
    def __init__(self, service: Service) -> None:
        self._svc = service

    def run(
        self,
        assets: Sequence[AnyAsset],
        timeframes: Sequence[TimeFrame],
        feats: Sequence[BarFeat],
        time_range: TimeRange | None = None,
        decimals: int = 2,
        sig: int = 3,
    ) -> None:
        if not assets:
            raise ValueError("'assets' must not be empty")
        if not timeframes:
            raise ValueError("'timeframes' must not be empty")
        if not feats:
            raise ValueError("'feats' must not be empty")

        tr = time_range or TimeRange(Time(0), Time.now())
        for asset in assets:
            for tf in timeframes:
                self._profile_one(asset, tf, feats, tr, decimals, sig)

        self.clear_cache()

    def summary(self, asset: AnyAsset, tf: TimeFrame) -> BarSummary:
        return _cached_load_summary(self._svc, asset, tf)

    def dist(self, asset: AnyAsset, tf: TimeFrame, feat: BarFeat) -> Dist:
        return _cached_load_dist(self._svc, asset, tf, feat)

    def size_bins(
        self, asset: AnyAsset, tf: TimeFrame, feat: BarFeat
    ) -> SizeBreaks:
        return self.summary(asset, tf)[feat].size_bins

    def sz_bins(
        self, asset: AnyAsset, tf: TimeFrame, feat: BarFeat
    ) -> SzBreaks:
        return self.summary(asset, tf)[feat].sz_bins

    def size_of(
        self, asset: AnyAsset, tf: TimeFrame, bar: Bar, feat: BarFeat
    ) -> Size:
        bins = self.size_bins(asset, tf, feat)
        return bins.size(_bar_feat_value(bar, feat))

    def sz_of(
        self, asset: AnyAsset, tf: TimeFrame, bar: Bar, feat: BarFeat
    ) -> Sz:
        bins = self.sz_bins(asset, tf, feat)
        return bins.sz(_bar_feat_value(bar, feat))

    @staticmethod
    def clear_cache() -> None:
        _cached_load_summary.cache_clear()
        _cached_load_dist.cache_clear()

    def _profile_one(
        self,
        asset: AnyAsset,
        tf: TimeFrame,
        feats: Sequence[BarFeat],
        time_range: TimeRange,
        decimals: int,
        sig: int,
    ) -> None:
        md = MarketData.bar_from_tf(tf)
        bars_df = self._svc.asset.load_df_range(asset, md, time_range)
        bars_df = bars_df.filter(pl.col("volume") > 0)  # pyright: ignore
        if bars_df.is_empty():
            log.warning(f"No bars with volume > 0 for {asset.iid} {tf}")
            return

        feat_df = BarStat.eval_features(
            bars_df, feats=feats, decimals=decimals, sig=sig
        )

        dists: dict[BarFeat, Dist] = {}
        for feat in feats:
            dist = BarStat.eval_dist(feat_df, feat)
            dists[feat] = dist
            self._svc.analytics.save(
                asset.info,
                md,
                _dist_name(feat),
                msgspec.msgpack.encode(dist),
                FileFormat.BIN,
            )

        summary = BarStat.eval_summary(asset.iid, tf, feat_df, dists)
        self._svc.analytics.save(
            asset.info,
            md,
            _summary_name(),
            msgspec.msgpack.encode(summary),
            FileFormat.BIN,
        )

        log.info(f"Profiled bars: {asset.iid} {tf} ({bars_df.height} bars)")


def _bar_feat_value(bar: Bar, feat: BarFeat) -> float:
    if bar.open == 0.0:
        return 0.0

    match feat:
        case BarFeat.RANGE:
            return (bar.high - bar.low) / bar.open * 100.0
        case BarFeat.BODY:
            return abs(bar.close - bar.open) / bar.open * 100.0
        case BarFeat.UPPER:
            return (bar.high - max(bar.open, bar.close)) / bar.open * 100.0
        case BarFeat.LOWER:
            return (min(bar.open, bar.close) - bar.low) / bar.open * 100.0
        case BarFeat.VOL:
            return bar.volume
        case BarFeat.VAL:
            return bar.volume * bar.close


@lru_cache(maxsize=100)
def _cached_load_summary(
    service: Service, asset: AnyAsset, tf: TimeFrame
) -> BarSummary:
    md = MarketData.bar_from_tf(tf)
    raw = service.analytics.load(
        asset.info, md, _summary_name(), FileFormat.BIN
    )
    assert isinstance(raw, bytes)

    return msgspec.msgpack.decode(raw, type=BarSummary)


@lru_cache(maxsize=200)
def _cached_load_dist(
    service: Service, asset: AnyAsset, tf: TimeFrame, feat: BarFeat
) -> Dist:
    md = MarketData.bar_from_tf(tf)
    raw = service.analytics.load(
        asset.info, md, _dist_name(feat), FileFormat.BIN
    )
    assert isinstance(raw, bytes)

    return msgspec.msgpack.decode(raw, type=Dist)


def _dist_name(feat: BarFeat) -> str:
    return f"bar.{feat}_dist"


def _summary_name() -> str:
    return "bar.summary"
