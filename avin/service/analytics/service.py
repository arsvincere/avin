# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence
from typing import Any

import polars as pl

from avin.core.file import FileFormat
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
        kind: FileFormat | None = None,
    ) -> bool:
        key = AnalyticsKey(i.provider, i.symbol, md, name, kind)

        return self._storage.is_exist(key)

    def save(
        self,
        i: InstrumentInfo,
        md: MarketData,
        name: str,
        data: AnalyticsData,
        kind: FileFormat,
    ) -> None:
        key = AnalyticsKey(i.provider, i.symbol, md, name, kind)

        match kind:
            case FileFormat.PARQUET:
                assert isinstance(data, pl.DataFrame)
                self._storage.save_df(key, data)

            case FileFormat.JSON:
                assert isinstance(data, dict | list)
                self._storage.save_json(key, data)

            case FileFormat.TEXT:
                assert isinstance(data, str)
                self._storage.save_txt(key, data)

            case FileFormat.BIN:
                assert isinstance(data, bytes)
                self._storage.save_bin(key, data)

    def load(
        self,
        i: InstrumentInfo,
        md: MarketData,
        name: str,
        kind: FileFormat,
        columns: Sequence[str] | None = None,
    ) -> AnalyticsData:
        key = AnalyticsKey(i.provider, i.symbol, md, name, kind)

        match kind:
            case FileFormat.PARQUET:
                return self._storage.load_df(key, columns=columns)

            case FileFormat.JSON:
                return self._storage.load_json(key)

            case FileFormat.TEXT:
                return self._storage.load_txt(key)

            case FileFormat.BIN:
                return self._storage.load_bin(key)

    def delete(
        self,
        i: InstrumentInfo,
        md: MarketData | None = None,
        name: str | None = None,
        kind: FileFormat | None = None,
    ) -> None:
        key = AnalyticsKey(i.provider, i.symbol, md, name, kind)
        self._storage.delete(key)
