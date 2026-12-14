# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from bisect import bisect_left, bisect_right
from enum import IntEnum

import msgspec

from avin.core.fmt import format_compact, format_table
from avin.platform.analytics.dist import Dist
from avin.platform.analytics.sz import Sz


class Size(IntEnum):
    """Quantile levels / Probabilities (p-values)

    Уровни квантилей, точки на CDF
    """

    GREATEST_SMALL = -7
    ANOMAL_SMALL = -6
    EXTRA_SMALL = -5
    VERY_SMALL = -4
    SMALLEST = -3
    SMALLER = -2
    SMALL = -1
    MID = 0
    BIG = 1
    BIGGER = 2
    BIGGEST = 3
    VERY_BIG = 4
    EXTRA_BIG = 5
    ANOMAL_BIG = 6
    GREATEST_BIG = 7

    def __str__(self) -> str:
        return _SIZE_NAMES[self]

    @property
    def begin(self) -> float:
        return _SIZE_PROBS[self][0]

    @property
    def end(self) -> float:
        return _SIZE_PROBS[self][1]

    @property
    def probs(self) -> tuple[float, float]:
        return _SIZE_PROBS[self]

    @property
    def sz(self) -> Sz:
        return _SIZE_TO_SZ[self]

    @classmethod
    def from_cdf(cls, value: float) -> Size:
        if value < 0.0 or value > 1.0:
            raise ValueError(f"Invalid CDF value: {value}")

        for threshold, size in _SIZE_THRESHOLDS:
            if value < threshold:
                return size

        return cls.GREATEST_BIG


class SizeBins(msgspec.Struct, frozen=True):
    """Quantiles / Bin edges / Cut points / Breaks

    Квантили, границы интервалов, значения самой случайной величины
    """

    sizes: tuple[Size, ...]
    begins: tuple[float, ...]
    ends: tuple[float, ...]

    def __str__(self) -> str:
        rows = [
            (str(s), format_compact(b), format_compact(e))
            for s, b, e in zip(
                self.sizes, self.begins, self.ends, strict=True
            )
        ]
        return format_table(("size", "begin", "end"), rows)

    def size(self, val: float) -> Size:
        """Return quantile bucket Size for a given feature value."""

        idx = bisect_right(self.ends, val)
        if idx >= len(self.sizes):
            return Size.GREATEST_BIG

        return self.sizes[idx]

    def begin(self, size: Size) -> float:
        return self.begins[size + 7]

    def end(self, size: Size) -> float:
        return self.ends[size + 7]

    def range(self, size: Size) -> tuple[float, float]:
        idx = size + 7
        return self.begins[idx], self.ends[idx]

    @classmethod
    def from_dist(cls, dist: Dist) -> SizeBins:
        sizes: list[Size] = []
        begins: list[float] = []
        ends: list[float] = []

        b = dist.vals[0]
        for size in Size:
            idx = bisect_left(dist.cdf_vals, size.end)
            e = b if idx < 0 else dist.vals[idx]
            sizes.append(size)
            begins.append(b)
            ends.append(e)
            b = e

        return cls(
            sizes=tuple(sizes),
            begins=tuple(begins),
            ends=tuple(ends),
        )


_SIZE_PROBS: dict[Size, tuple[float, float]] = {
    Size.GREATEST_SMALL: (0.00, 0.01),
    Size.ANOMAL_SMALL: (0.01, 0.03),
    Size.EXTRA_SMALL: (0.03, 0.05),
    Size.VERY_SMALL: (0.05, 0.10),
    Size.SMALLEST: (0.10, 0.20),
    Size.SMALLER: (0.20, 0.30),
    Size.SMALL: (0.30, 0.40),
    Size.MID: (0.40, 0.60),
    Size.BIG: (0.60, 0.70),
    Size.BIGGER: (0.70, 0.80),
    Size.BIGGEST: (0.80, 0.90),
    Size.VERY_BIG: (0.90, 0.95),
    Size.EXTRA_BIG: (0.95, 0.97),
    Size.ANOMAL_BIG: (0.97, 0.99),
    Size.GREATEST_BIG: (0.99, 1.00),
}

_SIZE_THRESHOLDS: tuple[tuple[float, Size], ...] = (
    (0.01, Size.GREATEST_SMALL),
    (0.03, Size.ANOMAL_SMALL),
    (0.05, Size.EXTRA_SMALL),
    (0.10, Size.VERY_SMALL),
    (0.20, Size.SMALLEST),
    (0.30, Size.SMALLER),
    (0.40, Size.SMALL),
    (0.60, Size.MID),
    (0.70, Size.BIG),
    (0.80, Size.BIGGER),
    (0.90, Size.BIGGEST),
    (0.95, Size.VERY_BIG),
    (0.97, Size.EXTRA_BIG),
    (0.99, Size.ANOMAL_BIG),
)

_SIZE_NAMES: dict[Size, str] = {
    Size.GREATEST_SMALL: "Greatest Small",
    Size.ANOMAL_SMALL: "Anomal Small",
    Size.EXTRA_SMALL: "Extra Small",
    Size.VERY_SMALL: "Very Small",
    Size.SMALLEST: "Smallest",
    Size.SMALLER: "Smaller",
    Size.SMALL: "Small",
    Size.MID: "Mid",
    Size.BIG: "Big",
    Size.BIGGER: "Bigger",
    Size.BIGGEST: "Biggest",
    Size.VERY_BIG: "Very Big",
    Size.EXTRA_BIG: "Extra Big",
    Size.ANOMAL_BIG: "Anomal Big",
    Size.GREATEST_BIG: "Greatest Big",
}

_SIZE_TO_SZ: dict[Size, Sz] = {
    Size.GREATEST_SMALL: Sz.XXS,
    Size.ANOMAL_SMALL: Sz.XXS,
    Size.EXTRA_SMALL: Sz.XXS,
    Size.VERY_SMALL: Sz.XXS,
    Size.SMALLEST: Sz.XS,
    Size.SMALLER: Sz.S,
    Size.SMALL: Sz.S,
    Size.MID: Sz.M,
    Size.BIG: Sz.L,
    Size.BIGGER: Sz.L,
    Size.BIGGEST: Sz.XL,
    Size.VERY_BIG: Sz.XXL,
    Size.EXTRA_BIG: Sz.XXL,
    Size.ANOMAL_BIG: Sz.XXL,
    Size.GREATEST_BIG: Sz.XXL,
}
