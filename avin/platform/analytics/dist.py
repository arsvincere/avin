# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from bisect import bisect_right

import msgspec
import polars as pl

from avin.core.fmt import Fmt


class Dist(msgspec.Struct, frozen=True):
    vals: tuple[float, ...]
    pdf_vals: tuple[float, ...]
    cdf_vals: tuple[float, ...]
    ccdf_vals: tuple[float, ...]

    def __str__(self) -> str:
        n = len(self.vals)
        idxs = range(n) if n <= 20 else [*range(10), -1, *range(n - 5, n)]
        rows = [
            ("...", "...", "...", "...")
            if i < 0
            else (
                Fmt.compact(self.vals[i]),
                f"{self.pdf_vals[i]:.4f}",
                f"{self.cdf_vals[i]:.4f}",
                f"{self.ccdf_vals[i]:.4f}",
            )
            for i in idxs
        ]
        return Fmt.table(("val", "pdf", "cdf", "ccdf"), rows)

    def pdf(self, value: float) -> float:
        """Probability Density Function (PDF) / Probability Mass Function
        P(X == x)

        Плотность (вероятность) каждого значения
        """
        idx = bisect_right(self.vals, value) - 1
        if idx < 0 or self.vals[idx] != value:
            return 0.0
        return self.pdf_vals[idx]

    def cdf(self, value: float) -> float:
        """Cumulative Distribution Function (CDF) / Percentile
        P(X <= x)

        Вероятность того, что значение будет меньше или равно текущему
        """
        idx = bisect_right(self.vals, value) - 1
        if idx < 0:
            return 0.0
        return self.cdf_vals[idx]

    def ccdf(self, value: float) -> float:
        """Complementary CDF (CCDF) / Survival Function (1 - CDF)
        P(X >= x)

        Вероятность пройти как минимум до x
        """
        idx = bisect_right(self.vals, value) - 1
        if idx < 0:
            return 1.0
        if value == self.vals[idx]:
            return self.ccdf_vals[idx]
        if idx + 1 < len(self.vals):
            return self.ccdf_vals[idx + 1]
        return 0.0

    @classmethod
    def from_series(cls, values: pl.Series) -> Dist:
        """Evaluate empirical distribution from a Polars Series.

        >>> values = pl.Series("amp", [0.2, 0.5, 0.5, 1.0])
        >>> d = Dist.from_series(values)
        >>> d.vals
        (0.2, 0.5, 1.0)
        >>> d.pdf_vals
        (0.25, 0.5, 0.25)
        >>> d.cdf_vals
        (0.25, 0.75, 1.0)
        >>> d.ccdf_vals
        (1.0, 0.75, 0.25)
        """

        if values.is_empty():
            raise ValueError("Cannot build distribution from empty series")

        # >>> s = pl.Series("color", ["r", "b", "r", "g", "b", "b"])
        # >>> s.value_counts()
        # shape: (3, 2)
        # ┌───────┬───────┐
        # │ color ┆ count │
        # │ ---   ┆ ---   │
        # │ str   ┆ u32   │
        # ╞═══════╪═══════╡
        # │ r     ┆ 2     │
        # │ g     ┆ 1     │
        # │ b     ┆ 3     │
        # └───────┴───────┘
        values_counts = values.value_counts(sort=False)
        values_counts = values_counts.sort(values.name)  # pyright: ignore
        total = values.len()

        # s = pl.Series("amp", [0.2, 0.5, 0.5, 1.0])
        # dist_df
        # shape: (3, 5)
        # ┌─────┬───────┬──────┬──────┬──────┐
        # │ val ┆ count ┆ pdf  ┆ cdf  ┆ ccdf │
        # │ --- ┆ ---   ┆ ---  ┆ ---  ┆ ---  │
        # │ f64 ┆ u32   ┆ f64  ┆ f64  ┆ f64  │
        # ╞═════╪═══════╪══════╪══════╪══════╡
        # │ 0.2 ┆ 1     ┆ 0.25 ┆ 0.25 ┆ 1.0  │
        # │ 0.5 ┆ 2     ┆ 0.5  ┆ 0.75 ┆ 0.75 │
        # │ 1.0 ┆ 1     ┆ 0.25 ┆ 1.0  ┆ 0.25 │
        # └─────┴───────┴──────┴──────┴──────┘
        dist_df = (
            values_counts.rename({values_counts.columns[0]: "val"})  # pyright: ignore
            .with_columns((pl.col("count") / total).alias("pdf"))
            .with_columns(
                pl.when(pl.int_range(0, pl.len()) == pl.len() - 1)  # pyright: ignore
                .then(1.0)
                .otherwise(pl.col("pdf").cum_sum().clip(0.0, 1.0))  # pyright: ignore
                .alias("cdf")
            )
            .with_columns(
                (1.0 - pl.col("cdf").shift(1, fill_value=0.0))  # pyright: ignore
                .clip(0.0, 1.0)
                .alias("ccdf"),
            )
        )

        return cls(
            vals=tuple(dist_df["val"].to_list()),
            pdf_vals=tuple(dist_df["pdf"].to_list()),
            cdf_vals=tuple(dist_df["cdf"].to_list()),
            ccdf_vals=tuple(dist_df["ccdf"].to_list()),
        )
