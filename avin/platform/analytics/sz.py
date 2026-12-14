# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from bisect import bisect_left, bisect_right
from enum import IntEnum

import msgspec

from avin.core.fmt import format_compact, format_table
from avin.platform.analytics.dist import Dist


class Sz(IntEnum):
    """Quantile levels / Probabilities (p-values)

    Уровни квантилей, точки на CDF
    """

    XXS = -3
    XS = -2
    S = -1
    M = 0
    L = 1
    XL = 2
    XXL = 3

    def __str__(self) -> str:
        return self.name

    @property
    def begin(self) -> float:
        return _SZ_PROBS[self][0]

    @property
    def end(self) -> float:
        return _SZ_PROBS[self][1]

    @property
    def probs(self) -> tuple[float, float]:
        return _SZ_PROBS[self]

    @classmethod
    def from_cdf(cls, value: float) -> Sz:
        if value < 0.0 or value > 1.0:
            raise ValueError(f"Invalid CDF value: {value}")

        for threshold, sz in _SZ_THRESHOLDS:
            if value < threshold:
                return sz

        return cls.XXL


class SzBins(msgspec.Struct, frozen=True):
    """Quantiles / Bin edges / Cut points / Breaks

    Квантили, границы интервалов, значения самой случайной величины
    """

    szs: tuple[Sz, ...]
    begins: tuple[float, ...]
    ends: tuple[float, ...]

    def __str__(self) -> str:
        rows = [
            (s.name, format_compact(b), format_compact(e))
            for s, b, e in zip(self.szs, self.begins, self.ends, strict=True)
        ]
        return format_table(("sz", "begin", "end"), rows)

    def sz(self, val: float) -> Sz:
        """Return quantile bucket Sz for a given feature value."""

        idx = bisect_right(self.ends, val)
        if idx >= len(self.szs):
            return Sz.XXL

        return self.szs[idx]

    def begin(self, sz: Sz) -> float:
        return self.begins[sz + 3]

    def end(self, sz: Sz) -> float:
        return self.ends[sz + 3]

    def range(self, sz: Sz) -> tuple[float, float]:
        idx = sz + 3
        return self.begins[idx], self.ends[idx]

    @classmethod
    def from_dist(cls, dist: Dist) -> SzBins:
        """Build 7 quantile bins (XXS .. XXL) from an empirical Dist.

        >>> dist = Dist(
        ...     vals=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
        ...     pdf_vals=(0.1,) * 10,
        ...     cdf_vals=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
        ...     ccdf_vals=(1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1),
        ... )
        >>> bins = SzBins.from_dist(dist)
        >>> bins.sz(0.05)
        <Sz.XXS: -3>
        >>> bins.sz(0.50)
        <Sz.M: 0>
        >>> bins.sz(0.95)
        <Sz.XXL: 3>
        """
        szs: list[Sz] = []
        begins: list[float] = []
        ends: list[float] = []

        b = dist.vals[0]
        for sz in Sz:
            idx = bisect_left(dist.cdf_vals, sz.end)
            e = b if idx < 0 else dist.vals[idx]
            szs.append(sz)
            begins.append(b)
            ends.append(e)
            b = e

        return cls(
            szs=tuple(szs),
            begins=tuple(begins),
            ends=tuple(ends),
        )


_SZ_PROBS: dict[Sz, tuple[float, float]] = {
    Sz.XXS: (0.00, 0.10),
    Sz.XS: (0.10, 0.20),
    Sz.S: (0.20, 0.40),
    Sz.M: (0.40, 0.60),
    Sz.L: (0.60, 0.80),
    Sz.XL: (0.80, 0.90),
    Sz.XXL: (0.90, 1.00),
}

_SZ_THRESHOLDS: tuple[tuple[float, Sz], ...] = (
    (0.10, Sz.XXS),
    (0.20, Sz.XS),
    (0.40, Sz.S),
    (0.60, Sz.M),
    (0.80, Sz.L),
    (0.90, Sz.XL),
)

# dbg
# if __name__ == "__main__":
#     import polars as pl
#
#     s = pl.Series(
#         "amp",
#         range(0, 101, 1),
#     )
#     dist = Dist.from_series(s)
#     bins = SzBins.from_dist(dist)
#
#     print(dist, "\n")
#     print(bins, "\n")
#     for v in range(0, 101, 1):
#         print(f"val={v:.2f} -> {bins.sz(v)}")
