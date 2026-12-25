# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import polars as pl
import pytest
from avin.domain.instrument.instrument_id import Symbol
from avin.domain.time.timeframe import TimeFrame
from avin.tool.analytics.bar.stat import BarFeat, BarStat


def _sample_bars_df() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "timestamp": [
                1_700_000_000_000_000_000 + i * 300_000_000_000
                for i in range(4)
            ],
            "open": [100.0, 100.0, 100.0, 100.0],
            "high": [110.0, 105.0, 108.0, 112.0],
            "low": [95.0, 90.0, 96.0, 98.0],
            "close": [105.0, 95.0, 100.0, 106.0],
            "volume": [1234.0, 0.0, 567.8, 2500.0],
        }
    )


def test_bar_feat_all_and_eval_features() -> None:
    assert BarFeat.all() == [
        BarFeat.RANGE,
        BarFeat.BODY,
        BarFeat.UPPER,
        BarFeat.LOWER,
        BarFeat.VOL,
        BarFeat.VAL,
    ]

    bars_df = _sample_bars_df()
    feat_df = BarStat.eval_features(bars_df, decimals=2, sig=3)

    assert feat_df.columns == [
        "timestamp",
        "range",
        "body",
        "upper",
        "lower",
        "vol",
        "val",
    ]
    # Bar 0: o=100, h=110, l=95, c=105, v=1234
    # -> range=15, body=5, upper=5, lower=5
    assert feat_df["range"].to_list() == [15.0, 15.0, 12.0, 14.0]
    assert feat_df["body"].to_list() == [5.0, 5.0, 0.0, 6.0]
    assert feat_df["upper"].to_list() == [5.0, 5.0, 8.0, 6.0]
    assert feat_df["lower"].to_list() == [5.0, 5.0, 4.0, 2.0]
    assert feat_df["vol"].to_list() == [1230.0, 0.0, 568.0, 2500.0]
    assert feat_df["val"].to_list() == [130000.0, 0.0, 56800.0, 265000.0]


def test_bar_stat_eval_dist_and_summary() -> None:
    symbol = Symbol.parse("BYBIT.PERPETUAL.BTCUSDT")
    bars_df = _sample_bars_df()
    feats = [BarFeat.RANGE, BarFeat.VOL]

    feat_df = BarStat.eval_features(bars_df, feats=feats)
    dists = {feat: BarStat.eval_dist(feat_df, feat) for feat in feats}
    summary = BarStat.eval_summary(symbol, TimeFrame.M5, feat_df, dists)

    assert summary.symbol == symbol
    assert summary.tf is TimeFrame.M5
    assert summary.count == 4
    assert summary.get(BarFeat.RANGE) is summary[BarFeat.RANGE]
    assert summary.get(BarFeat.BODY) is None

    range_sum = summary[BarFeat.RANGE]
    assert range_sum.min == 12.0
    assert range_sum.max == 15.0
    assert "range" in str(range_sum)
    assert "BYBIT.PERPETUAL.BTCUSDT [5M]" in str(summary)

    empty_df = feat_df.clear()
    with pytest.raises(ValueError, match="Cannot build BarSummary"):
        BarStat.eval_summary(symbol, TimeFrame.M5, empty_df, dists)
