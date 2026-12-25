# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import polars as pl

from avin.domain.asset.any import AnyAsset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot
from avin.domain.chart.bar import Bar
from avin.domain.data.market_data import MarketData
from avin.domain.footprint.tick import Tick
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.service.asset.loader import DataLoader
from avin.service.df import DfMapper
from avin.service.instruments.service import InstrumentsService
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey


class AssetService:
    def __init__(
        self,
        storage: DataStorage,
        instruments_service: InstrumentsService,
    ) -> None:
        self._storage = storage
        self._instruments = instruments_service

    def asset(self, iid: InstrumentId, make_loader: bool = True) -> AnyAsset:
        info = self._instruments.get_instrument(iid)
        if make_loader:
            loader = self._make_loader(info)
        else:
            loader = None

        match info.category:
            case Category.SPOT:
                return Spot(info, loader)
            case Category.PERPETUAL:
                return Perpetual(info, loader)
            case _:
                raise ValueError(
                    f"Unsupported asset category '{info.category}'"
                )

    def spot(self, iid: InstrumentId, make_loader: bool = True) -> Spot:
        info = self._instruments.get_instrument(iid)
        if make_loader:
            loader = self._make_loader(info)
        else:
            loader = None

        return Spot(info, loader)

    def perp(self, iid: InstrumentId, make_loader: bool = True) -> Perpetual:
        info = self._instruments.get_instrument(iid)
        if make_loader:
            loader = self._make_loader(info)
        else:
            loader = None

        return Perpetual(info, loader)

    def load_df(
        self,
        asset: AnyAsset,
        md: MarketData,
        rows: int,
    ) -> pl.DataFrame:
        md_key = DataKey(asset.provider, asset.symbol, md)
        df = self._storage.load_last_rows(md_key, rows)
        if df is None:
            raise LookupError(f"No data found for '{asset}' ({md})")

        return df

    def load_df_days(
        self,
        asset: AnyAsset,
        md: MarketData,
        days: int,
    ) -> pl.DataFrame:
        md_key = DataKey(asset.provider, asset.symbol, md)
        df = self._storage.load_last_days(md_key, days)
        if df is None:
            raise LookupError(f"No data found for '{asset}' ({md})")

        return df

    def load_df_range(
        self,
        asset: AnyAsset,
        md: MarketData,
        tr: TimeRange,
    ) -> pl.DataFrame:
        md_key = DataKey(asset.provider, asset.symbol, md)
        df = self._storage.load_range(md_key, tr)
        if df is None:
            raise LookupError(f"No data found for '{asset}' ({md}) in {tr}")

        return df

    def load_bars(
        self,
        asset: AnyAsset,
        tf: TimeFrame,
        bars: int,
    ) -> list[Bar]:
        df = self.load_df(asset, MarketData.from_tf(tf), bars)

        return DfMapper.to_bars(df)

    def load_bars_days(
        self,
        asset: AnyAsset,
        tf: TimeFrame,
        days: int,
    ) -> list[Bar]:
        df = self.load_df_days(asset, MarketData.from_tf(tf), days)

        return DfMapper.to_bars(df)

    def load_bars_range(
        self,
        asset: AnyAsset,
        tf: TimeFrame,
        tr: TimeRange,
    ) -> list[Bar]:
        df = self.load_df_range(asset, MarketData.from_tf(tf), tr)

        return DfMapper.to_bars(df)

    def load_ticks(
        self,
        asset: AnyAsset,
        ticks: int,
    ) -> list[Tick]:
        df = self.load_df(asset, MarketData.TICK, ticks)

        return DfMapper.to_ticks(df)

    def load_ticks_days(
        self,
        asset: AnyAsset,
        days: int,
    ) -> list[Tick]:
        df = self.load_df_days(asset, MarketData.TICK, days)

        return DfMapper.to_ticks(df)

    def load_ticks_range(
        self,
        asset: AnyAsset,
        tr: TimeRange,
    ) -> list[Tick]:
        df = self.load_df_range(asset, MarketData.TICK, tr)

        return DfMapper.to_ticks(df)

    def _make_loader(self, info: InstrumentInfo) -> DataLoader:
        return DataLoader(info, self._storage)
