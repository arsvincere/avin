# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import polars as pl
import pytest
from avin.tool.analytics.dist import Dist


def test_dist_from_series_and_queries() -> None:
    s = pl.Series("amp", [0.2, 0.5, 0.5, 1.0])
    dist = Dist.from_series(s)

    assert dist.vals == (0.2, 0.5, 1.0)
    assert dist.pdf_vals == pytest.approx((0.25, 0.5, 0.25))
    assert dist.cdf_vals == pytest.approx((0.25, 0.75, 1.0))
    assert dist.ccdf_vals == pytest.approx((1.0, 0.75, 0.25))

    # pdf: exact hits vs misses
    assert dist.pdf(0.1) == 0.0
    assert dist.pdf(0.2) == pytest.approx(0.25)
    assert dist.pdf(0.35) == 0.0
    assert dist.pdf(0.5) == pytest.approx(0.5)
    assert dist.pdf(1.5) == 0.0

    # cdf: below min, on points, between points, above max
    assert dist.cdf(0.1) == 0.0
    assert dist.cdf(0.2) == pytest.approx(0.25)
    assert dist.cdf(0.4) == pytest.approx(0.25)
    assert dist.cdf(0.5) == pytest.approx(0.75)
    assert dist.cdf(1.0) == pytest.approx(1.0)
    assert dist.cdf(2.0) == pytest.approx(1.0)

    # ccdf: below min, on points, between points, above max
    assert dist.ccdf(0.1) == 1.0
    assert dist.ccdf(0.2) == pytest.approx(1.0)
    assert dist.ccdf(0.3) == pytest.approx(0.75)
    assert dist.ccdf(0.5) == pytest.approx(0.75)
    assert dist.ccdf(0.8) == pytest.approx(0.25)
    assert dist.ccdf(1.0) == pytest.approx(0.25)
    assert dist.ccdf(1.5) == 0.0


def test_dist_empty_series_raises_and_str_formatting() -> None:
    with pytest.raises(ValueError, match="Cannot build distribution"):
        Dist.from_series(pl.Series("empty", [], dtype=pl.Float64))

    short_dist = Dist.from_series(pl.Series("x", [1.0, 2.0, 3.0]))
    short_str = str(short_dist)
    assert "val" in short_str
    assert "..." not in short_str

    long_dist = Dist.from_series(pl.Series("x", list(range(1, 26))))
    long_str = str(long_dist)
    assert "..." in long_str
