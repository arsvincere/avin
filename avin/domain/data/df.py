# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Iterable

import polars as pl

from avin.domain.chart.bar import Bar
from avin.domain.chrono.time import Time
from avin.domain.footprint.tick import Tick
from avin.domain.market.side import Side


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
            "timestamp": pl.Int64,
            "side": pl.Int8,
            "price": pl.Float64,
            "quantity": pl.Float64,
            "amount": pl.Float64,
        }
    )

    BIN_SCHEMA = pl.Struct(
        {
            "price": pl.Float64,
            "vol": pl.Float64,
            "vol_b": pl.Float64,
            "vol_s": pl.Float64,
            "amount": pl.Float64,
            "amount_b": pl.Float64,
            "amount_s": pl.Float64,
            "trades": pl.Int64,
            "trades_b": pl.Int64,
            "trades_s": pl.Int64,
        }
    )

    CLUSTER_SCHEMA = pl.Schema(
        {
            "timestamp": pl.Int64,
            "open": pl.Float64,
            "high": pl.Float64,
            "low": pl.Float64,
            "close": pl.Float64,
            "vol": pl.Float64,
            "vol_b": pl.Float64,
            "vol_s": pl.Float64,
            "amount": pl.Float64,
            "amount_b": pl.Float64,
            "amount_s": pl.Float64,
            "trades": pl.Int64,
            "trades_b": pl.Int64,
            "trades_s": pl.Int64,
            "poc_price": pl.Float64,
            "bins": pl.List(BIN_SCHEMA),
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
            datetimes.append(str(bar.time))
            opens.append(bar.open)
            highs.append(bar.high)
            lows.append(bar.low)
            closes.append(bar.close)
            volumes.append(bar.volume)
            timestamps.append(bar.time.ts)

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
        rows = df.select(  # pyright: ignore
            "open", "high", "low", "close", "volume", "timestamp"
        ).iter_rows()

        return [Bar(Time(ts), o, h, l, c, v) for (o, h, l, c, v, ts) in rows]

    @staticmethod
    def from_ticks(ticks: Iterable[Tick]) -> pl.DataFrame:
        sides: list[int] = []
        prices: list[float] = []
        quantities: list[float] = []
        amounts: list[float] = []
        timestamps: list[int] = []

        for tick in ticks:
            sides.append(1 if tick.side is Side.BUY else -1)
            prices.append(tick.price)
            quantities.append(tick.qty)
            amounts.append(tick.amount)
            timestamps.append(tick.time.ts)

        return pl.DataFrame(
            {
                "timestamp": timestamps,
                "side": sides,
                "price": prices,
                "quantity": quantities,
                "amount": amounts,
            },
            schema=DfMapper.TICK_SCHEMA,
        )

    @staticmethod
    def to_ticks(df: pl.DataFrame) -> list[Tick]:
        rows = df.select(  # pyright: ignore
            "timestamp", "side", "price", "quantity", "amount"
        ).iter_rows()

        return [
            Tick(Time(ts), Side(side), price, qty, amount)
            for (ts, side, price, qty, amount) in rows
        ]
