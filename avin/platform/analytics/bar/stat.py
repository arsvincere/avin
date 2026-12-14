# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence
from enum import StrEnum

import msgspec
import polars as pl
from avin.core.fmt import format_compact, format_int, format_table
from avin.domain.chrono.time import Time
from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.instrument.instrument_id import InstrumentId
from avin.platform.analytics.dist import Dist
from avin.platform.analytics.size import SizeBins
from avin.platform.analytics.sz import SzBins

# TODO: кажется это все уезжает в avin/feature/bar


class BarFeat(StrEnum):
    RANGE = "range"
    BODY = "body"
    UPPER = "upper"
    LOWER = "lower"
    VOL = "vol"
    VAL = "val"

    @staticmethod
    def all() -> list[BarFeat]:
        return list(BarFeat)


class BarFeatSummary(msgspec.Struct, frozen=True):
    feat: BarFeat
    min: float
    max: float
    avg: float
    median: float
    mode: float
    sz_bins: SzBins
    size_bins: SizeBins

    def __str__(self) -> str:
        headers = ("feat", "min", "max", "avg", "median", "mode")
        row = (
            self.feat.value,
            format_compact(self.min),
            format_compact(self.max),
            format_compact(self.avg),
            format_compact(self.median),
            format_compact(self.mode),
        )
        return format_table(headers, [row], border=False)


class BarSummary(msgspec.Struct, frozen=True):
    iid: InstrumentId
    tf: TimeFrame
    count: int
    begin: Time
    end: Time
    feats: dict[BarFeat, BarFeatSummary]

    def __getitem__(self, feat: BarFeat) -> BarFeatSummary:
        return self.feats[feat]

    def __str__(self) -> str:
        title = (
            f"{self.iid} [{self.tf}]  "
            f"bars={format_int(self.count)}  "
            f"({self.begin} - {self.end})"
        )
        headers = ("feat", "min", "max", "avg", "median", "mode")
        rows = [
            (
                fs.feat.value,
                format_compact(fs.min),
                format_compact(fs.max),
                format_compact(fs.avg),
                format_compact(fs.median),
                format_compact(fs.mode),
            )
            for fs in self.feats.values()
        ]
        aligns = ("left", "right", "right", "right", "right", "right")
        table = format_table(headers, rows, alignments=aligns, border=False)
        return f"{title}\n{table}"

    def get(self, feat: BarFeat) -> BarFeatSummary | None:
        return self.feats.get(feat)


class BarStat:
    @staticmethod
    def eval_features(
        bars_df: pl.DataFrame,
        feats: Sequence[BarFeat] | None = None,
        decimals: int = 2,
        sig: int = 3,
    ) -> pl.DataFrame:
        selected = tuple(feats) if feats is not None else tuple(BarFeat)
        exprs = [pl.col("timestamp")]
        for feat in selected:
            exprs.append(_feat_expr(feat, decimals, sig))

        return bars_df.select(exprs)

    @staticmethod
    def eval_dist(feat_df: pl.DataFrame, feat: BarFeat) -> Dist:
        return Dist.from_series(feat_df[feat])

    @staticmethod
    def eval_summary(
        iid: InstrumentId,
        tf: TimeFrame,
        feat_df: pl.DataFrame,
        dists: dict[BarFeat, Dist],
    ) -> BarSummary:
        if feat_df.is_empty():
            raise ValueError("Cannot build BarSummary from empty DataFrame")

        ts_col = feat_df["timestamp"]
        summaries: dict[BarFeat, BarFeatSummary] = {}
        for feat, dist in dists.items():
            series = feat_df[feat]
            summaries[feat] = _eval_feat_summary(feat, series, dist)

        return BarSummary(
            iid=iid,
            tf=tf,
            count=feat_df.height,
            begin=Time(int(ts_col[0])),
            end=Time(int(ts_col[-1])),
            feats=summaries,
        )


def _round_sig_expr(expr: pl.Expr, sig: int) -> pl.Expr:
    power = (sig - 1 - expr.abs().log10().floor()).cast(pl.Int32)
    scale = pl.lit(10.0).pow(power)
    return (
        pl.when(expr == 0.0)
        .then(0.0)
        .otherwise((expr * scale).round(0) / scale)
    )


def _feat_expr(feat: BarFeat, decimals: int, sig: int) -> pl.Expr:
    o = pl.col("open")
    h = pl.col("high")
    l = pl.col("low")
    c = pl.col("close")
    v = pl.col("volume")

    match feat:
        case BarFeat.RANGE:
            return ((h - l) / o * 100.0).round(decimals).alias(feat)
        case BarFeat.BODY:
            return ((c - o).abs() / o * 100.0).round(decimals).alias(feat)
        case BarFeat.UPPER:
            top = pl.max_horizontal(o, c)
            return ((h - top) / o * 100.0).round(decimals).alias(feat)
        case BarFeat.LOWER:
            bot = pl.min_horizontal(o, c)
            return ((bot - l) / o * 100.0).round(decimals).alias(feat)
        case BarFeat.VOL:
            return _round_sig_expr(v, sig).alias(feat)
        case BarFeat.VAL:
            return _round_sig_expr(v * c, sig).alias(feat)


def _eval_feat_summary(
    feat: BarFeat, series: pl.Series, dist: Dist
) -> BarFeatSummary:
    return BarFeatSummary(
        feat=feat,
        min=float(series.min()),  # type: ignore[arg-type]
        max=float(series.max()),  # type: ignore[arg-type]
        avg=float(series.mean()),  # type: ignore[arg-type]
        median=float(series.median()),  # type: ignore[arg-type]
        mode=float(series.mode().mean()),  # type: ignore[arg-type]
        sz_bins=SzBins.from_dist(dist),
        size_bins=SizeBins.from_dist(dist),
    )


# dbg
# if __name__ == "__main__":
#     bars_df = pl.DataFrame(
#         {
#             "timestamp": [
#                 1_700_000_000_000_000_000 + i * 300_000_000_000
#                 for i in range(5)
#             ],
#             "open": [100.0, 101.0, 102.0, 101.5, 103.0],
#             "high": [102.0, 103.5, 104.0, 103.0, 106.0],
#             "low": [99.5, 100.5, 101.0, 100.0, 102.5],
#             "close": [101.0, 102.0, 101.5, 103.0, 105.5],
#             "volume": [12.5, 25.0, 18.0, 40.0, 55.0],
#         }
#     )
#
#     iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
#     tf = TimeFrame.M5
#     feats = (BarFeat.RANGE, BarFeat.BODY, BarFeat.VAL)
#
#     feat_df = BarStat.eval_features(bars_df, feats=feats)
#     dists = {feat: BarStat.eval_dist(feat_df, feat) for feat in feats}
#     summary = BarStat.eval_summary(iid, tf, feat_df, dists)
#
#     print(summary)
#     print()
#     print(summary[BarFeat.RANGE])
#     print()
#     print(summary[BarFeat.RANGE].sz_bins)
