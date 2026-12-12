# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterable

import polars as pl

from avin.domain.chart.bar import Bar
from avin.domain.footprint.tick import Tick
from avin.domain.market.side import Side
from avin.domain.time.time import Time


class DfMapper:
    BAR_SCHEMA = pl.Schema(
        {
            "datetime": pl.String,
            "open": pl.Float64,
            "high": pl.Float64,
            "low": pl.Float64,
            "close": pl.Float64,
            "volume": pl.Float64,
            "timestamp": pl.Int64,
        }
    )

    TICK_SCHEMA = pl.Schema(
        {
            "datetime": pl.String,
            "side": pl.Int8,
            "price": pl.Float64,
            "quantity": pl.Float64,
            "amount": pl.Float64,
            "timestamp": pl.Int64,
        }
    )

    @staticmethod
    def from_bars(bars: Iterable[Bar]) -> pl.DataFrame:
        datetimes: list[str] = []
        opens: list[float] = []
        highs: list[float] = []
        lows: list[float] = []
        closes: list[float] = []
        volumes: list[float] = []
        timestamps: list[int] = []

        for bar in bars:
            datetimes.append(str(bar.t))
            opens.append(bar.o)
            highs.append(bar.h)
            lows.append(bar.l)
            closes.append(bar.c)
            volumes.append(bar.v)
            timestamps.append(bar.t.ts)

        return pl.DataFrame(
            {
                "datetime": datetimes,
                "open": opens,
                "high": highs,
                "low": lows,
                "close": closes,
                "volume": volumes,
                "timestamp": timestamps,
            },
            schema=DfMapper.BAR_SCHEMA,
        )

    @staticmethod
    def to_bars(df: pl.DataFrame) -> list[Bar]:
        rows = df.select(
            "open", "high", "low", "close", "volume", "timestamp"
        ).iter_rows()

        return [Bar(Time(ts), o, h, l, c, v) for (o, h, l, c, v, ts) in rows]

    @staticmethod
    def from_ticks(ticks: Iterable[Tick]) -> pl.DataFrame:
        datetimes: list[str] = []
        sides: list[int] = []
        prices: list[float] = []
        quantities: list[float] = []
        amounts: list[float] = []
        timestamps: list[int] = []

        for tick in ticks:
            datetimes.append(str(tick.time))
            sides.append(1 if tick.side is Side.BUY else -1)
            prices.append(tick.price)
            quantities.append(tick.qty)
            amounts.append(tick.amount)
            timestamps.append(tick.time.ts)

        return pl.DataFrame(
            {
                "datetime": datetimes,
                "side": sides,
                "price": prices,
                "quantity": quantities,
                "amount": amounts,
                "timestamp": timestamps,
            },
            schema=DfMapper.TICK_SCHEMA,
        )

    @staticmethod
    def to_ticks(df: pl.DataFrame) -> list[Tick]:
        rows = df.select(
            "side", "price", "quantity", "amount", "timestamp"
        ).iter_rows()

        return [
            Tick(Time(ts), Side(side), price, qty, amount)
            for (side, price, qty, amount, ts) in rows
        ]
