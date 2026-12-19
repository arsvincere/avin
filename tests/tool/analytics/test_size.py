# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import polars as pl
import pytest
from avin.tool.analytics.dist import Dist
from avin.tool.analytics.size import Size, SizeBins
from avin.tool.analytics.sz import Sz


def test_size_properties_and_from_cdf() -> None:
    assert str(Size.GREATEST_SMALL) == "Greatest Small"
    assert str(Size.MID) == "Mid"
    assert str(Size.GREATEST_BIG) == "Greatest Big"

    assert Size.MID.begin == 0.40
    assert Size.MID.end == 0.60
    assert Size.MID.probs == (0.40, 0.60)
    assert Size.MID.sz is Sz.M
    assert Size.GREATEST_SMALL.sz is Sz.XXS
    assert Size.GREATEST_BIG.sz is Sz.XXL

    assert Size.from_cdf(0.0) is Size.GREATEST_SMALL
    assert Size.from_cdf(0.50) is Size.MID
    assert Size.from_cdf(0.995) is Size.GREATEST_BIG
    assert Size.from_cdf(1.0) is Size.GREATEST_BIG

    with pytest.raises(ValueError, match="Invalid CDF value"):
        Size.from_cdf(-0.01)
    with pytest.raises(ValueError, match="Invalid CDF value"):
        Size.from_cdf(1.01)


def test_size_bins_from_dist_and_lookup() -> None:
    dist = Dist.from_series(pl.Series("v", [float(i) for i in range(1, 101)]))
    bins = SizeBins.from_dist(dist)

    assert len(bins.sizes) == 15
    assert bins.begin(Size.GREATEST_SMALL) == 1.0
    assert bins.end(Size.GREATEST_SMALL) == 1.0
    assert bins.range(Size.MID) == (40.0, 60.0)

    assert bins.size(0.5) is Size.GREATEST_SMALL
    assert bins.size(50.0) is Size.MID
    assert bins.size(100.0) is Size.GREATEST_BIG
    assert bins.size(200.0) is Size.GREATEST_BIG

    table_str = str(bins)
    assert "Greatest Small" in table_str
    assert "Greatest Big" in table_str
