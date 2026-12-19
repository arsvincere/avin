# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import polars as pl
import pytest
from avin.tool.analytics.dist import Dist
from avin.tool.analytics.sz import Sz, SzBins


def test_sz_properties_and_from_cdf() -> None:
    assert [str(s) for s in Sz] == ["XXS", "XS", "S", "M", "L", "XL", "XXL"]

    assert Sz.XXS.begin == 0.00
    assert Sz.XXS.end == 0.10
    assert Sz.XXS.probs == (0.00, 0.10)

    assert Sz.M.begin == 0.40
    assert Sz.M.end == 0.60
    assert Sz.M.probs == (0.40, 0.60)

    assert Sz.XXL.begin == 0.90
    assert Sz.XXL.end == 1.00
    assert Sz.XXL.probs == (0.90, 1.00)

    assert Sz.from_cdf(0.0) is Sz.XXS
    assert Sz.from_cdf(0.09) is Sz.XXS
    assert Sz.from_cdf(0.10) is Sz.XS
    assert Sz.from_cdf(0.30) is Sz.S
    assert Sz.from_cdf(0.50) is Sz.M
    assert Sz.from_cdf(0.70) is Sz.L
    assert Sz.from_cdf(0.85) is Sz.XL
    assert Sz.from_cdf(0.95) is Sz.XXL
    assert Sz.from_cdf(1.0) is Sz.XXL

    with pytest.raises(ValueError, match="Invalid CDF value"):
        Sz.from_cdf(-0.01)
    with pytest.raises(ValueError, match="Invalid CDF value"):
        Sz.from_cdf(1.01)


def test_sz_bins_from_dist_and_lookup() -> None:
    dist = Dist.from_series(pl.Series("v", [float(i) for i in range(0, 101)]))
    bins = SzBins.from_dist(dist)

    assert len(bins.szs) == 7
    assert bins.begin(Sz.XXS) == 0.0
    assert bins.end(Sz.XXS) == 10.0
    assert bins.range(Sz.M) == (40.0, 60.0)

    assert bins.sz(5.0) is Sz.XXS
    assert bins.sz(15.0) is Sz.XS
    assert bins.sz(30.0) is Sz.S
    assert bins.sz(50.0) is Sz.M
    assert bins.sz(70.0) is Sz.L
    assert bins.sz(85.0) is Sz.XL
    assert bins.sz(95.0) is Sz.XXL
    assert bins.sz(200.0) is Sz.XXL

    table_str = str(bins)
    assert "XXS" in table_str
    assert "XXL" in table_str
