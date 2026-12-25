# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence
from typing import Any

import polars as pl

from avin.domain.data.data_kind import DataKind
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.storage.analytics_key import AnalyticsKey
from avin.storage.analytics_storage import AnalyticsStorage

type AnalyticsData = pl.DataFrame | dict[str, Any] | list[Any] | str | bytes


class AnalyticsService:
    def __init__(self, storage: AnalyticsStorage) -> None:
        self._storage = storage

    def is_exist(
        self,
        i: InstrumentInfo,
        md: MarketData | None = None,
        name: str | None = None,
        kind: DataKind | None = None,
    ) -> bool:
        key = AnalyticsKey(i.provider, i.symbol, md, name, kind)

        return self._storage.is_exist(key)

    def save(
        self,
        i: InstrumentInfo,
        md: MarketData,
        name: str,
        data: AnalyticsData,
        kind: DataKind,
    ) -> None:
        key = AnalyticsKey(i.provider, i.symbol, md, name, kind)

        match kind:
            case DataKind.DF:
                assert isinstance(data, pl.DataFrame)
                self._storage.save_df(key, data)

            case DataKind.JSON:
                assert isinstance(data, dict | list)
                self._storage.save_json(key, data)

            case DataKind.TEXT:
                assert isinstance(data, str)
                self._storage.save_txt(key, data)

            case DataKind.BIN:
                assert isinstance(data, bytes)
                self._storage.save_bin(key, data)

    def load(
        self,
        i: InstrumentInfo,
        md: MarketData,
        name: str,
        kind: DataKind,
        columns: Sequence[str] | None = None,
    ) -> AnalyticsData:
        key = AnalyticsKey(i.provider, i.symbol, md, name, kind)

        match kind:
            case DataKind.DF:
                return self._storage.load_df(key, columns=columns)

            case DataKind.JSON:
                return self._storage.load_json(key)

            case DataKind.TEXT:
                return self._storage.load_txt(key)

            case DataKind.BIN:
                return self._storage.load_bin(key)

    def delete(
        self,
        i: InstrumentInfo,
        md: MarketData | None = None,
        name: str | None = None,
        kind: DataKind | None = None,
    ) -> None:
        key = AnalyticsKey(i.provider, i.symbol, md, name, kind)
        self._storage.delete(key)
