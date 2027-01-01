# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import gc

import polars as pl

from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.chrono.year import Year
from avin.domain.data.df import DfMapper
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.symbol import Symbol
from avin.service.data.result import DataConvertResult
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey


# FIX: incremental convert
class TickConverter:
    def __init__(self, storage: DataStorage) -> None:
        self._storage = storage

    def convert_tick(
        self,
        provider: Provider,
        symbol: Symbol,
        target: MarketData,
        year: Year | None,
    ) -> DataConvertResult:
        if target.is_time_cluster:
            return self._time_cluster(provider, symbol, target, year)

        raise NotImplementedError(
            f"Not implemented converting ticks to {target}"
        )

    def _time_cluster(
        self,
        provider: Provider,
        symbol: Symbol,
        target: MarketData,
        year: Year | None,
    ) -> DataConvertResult:
        source = MarketData.TICK
        tf = target.to_tf()
        md_key = DataKey(provider, symbol, source)

        if year is not None:
            year_key = md_key + year
            years = [year] if self._storage.is_exist(year_key) else []
        else:
            years = self._storage.available_years(md_key)

        if not years:
            return DataConvertResult(provider, symbol, source, target, ())

        converted: list[tuple[Year, int]] = []
        for y in years:
            days = self._storage.available_days(md_key + y)

            parts: list[pl.DataFrame] = []
            for day in days:
                day_key = DataKey(provider, symbol, source, y, day)
                ticks_df = self._storage.load_file(day_key)
                parts.append(_ticks_to_time_clusters(ticks_df, tf))
                del ticks_df

            out_df = pl.concat(parts) if len(parts) > 1 else parts[0]
            del parts

            dst_key = DataKey(provider, symbol, target, y)
            self._storage.save_file(dst_key, out_df)

            converted.append((y, out_df.height))
            del out_df

            gc.collect()

        return DataConvertResult(
            provider, symbol, source, target, tuple(converted)
        )

    def _vol_cluster(self) -> None:
        raise NotImplementedError("Volume clusters are not implemented yet")

    def _amount_cluster(self) -> None:
        raise NotImplementedError("Amount clusters are not implemented yet")

    def _trades_cluster(self) -> None:
        raise NotImplementedError("Trades clusters are not implemented yet")


def _ticks_to_time_clusters(
    ticks_df: pl.DataFrame,
    tf: TimeFrame,
) -> pl.DataFrame:
    step = tf.nanos
    is_buy = pl.col("side") == 1
    is_sell = pl.col("side") == -1

    with_frame = ticks_df.with_columns(  # type: ignore
        ((pl.col("timestamp") // step) * step).alias("cluster_ts")
    )

    bins_df = (
        with_frame.group_by(  # type: ignore
            "cluster_ts", "price", maintain_order=True
        )
        .agg(
            pl.col("quantity").sum().alias("vol"),
            pl.col("quantity")
            .filter(is_buy)
            .sum()
            .fill_null(0.0)
            .alias("vol_b"),
            pl.col("quantity")
            .filter(is_sell)
            .sum()
            .fill_null(0.0)
            .alias("vol_s"),
            pl.col("amount").sum().alias("amount"),
            pl.col("amount")
            .filter(is_buy)
            .sum()
            .fill_null(0.0)
            .alias("amount_b"),
            pl.col("amount")
            .filter(is_sell)
            .sum()
            .fill_null(0.0)
            .alias("amount_s"),
            pl.len().cast(pl.Int64).alias("trades"),
            is_buy.sum().cast(pl.Int64).alias("trades_b"),
            is_sell.sum().cast(pl.Int64).alias("trades_s"),
        )
        .sort("cluster_ts", "price")
    )

    nested_bins = bins_df.group_by(  # type: ignore
        "cluster_ts", maintain_order=True
    ).agg(
        pl.struct(  # type: ignore
            [f.name for f in DfMapper.BIN_SCHEMA.fields]
        ).alias("bins"),
        pl.col("price")  # type: ignore
        .sort_by("vol", descending=True)
        .first()
        .alias("poc_price"),
    )

    ohlc_df = with_frame.group_by(  # type: ignore
        "cluster_ts", maintain_order=True
    ).agg(
        pl.col("price").first().alias("open"),
        pl.col("price").max().alias("high"),
        pl.col("price").min().alias("low"),
        pl.col("price").last().alias("close"),
        pl.col("quantity").sum().alias("vol"),
        pl.col("quantity").filter(is_buy).sum().fill_null(0.0).alias("vol_b"),
        pl.col("quantity")
        .filter(is_sell)
        .sum()
        .fill_null(0.0)
        .alias("vol_s"),
        pl.col("amount").sum().alias("amount"),
        pl.col("amount")
        .filter(is_buy)
        .sum()
        .fill_null(0.0)
        .alias("amount_b"),
        pl.col("amount")
        .filter(is_sell)
        .sum()
        .fill_null(0.0)
        .alias("amount_s"),
        pl.len().cast(pl.Int64).alias("trades"),
        is_buy.sum().cast(pl.Int64).alias("trades_b"),
        is_sell.sum().cast(pl.Int64).alias("trades_s"),
    )

    result = ohlc_df.join(nested_bins, on="cluster_ts", how="inner").rename(
        {"cluster_ts": "timestamp"}
    )

    return result.select(  # type: ignore
        list(DfMapper.CLUSTER_SCHEMA.names())
    )
