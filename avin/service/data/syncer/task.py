# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.chrono.day import Day
from avin.domain.chrono.year import Year
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.symbol import Symbol
from avin.storage.data_key import DataKey


class DownloadBarTask(msgspec.Struct, frozen=True):
    provider: Provider
    symbol: Symbol
    md: MarketData
    year: Year

    @property
    def key(self) -> DataKey:
        return DataKey(self.provider, self.symbol, self.md, self.year)


class DownloadTickTask(msgspec.Struct, frozen=True):
    provider: Provider
    symbol: Symbol
    day: Day

    @property
    def key(self) -> DataKey:
        return DataKey(
            self.provider,
            self.symbol,
            MarketData.TICK,
            self.day.year,
            self.day,
        )


class ConvertBarTask(msgspec.Struct, frozen=True):
    provider: Provider
    symbol: Symbol
    source_md: MarketData
    target_md: MarketData
    year: Year

    @property
    def source_key(self) -> DataKey:
        return DataKey(self.provider, self.symbol, self.source_md, self.year)

    @property
    def target_key(self) -> DataKey:
        return DataKey(self.provider, self.symbol, self.target_md, self.year)


class UpdateTask(msgspec.Struct, frozen=True):
    provider: Provider
    symbol: Symbol
    md: MarketData

    @property
    def md_key(self) -> DataKey:
        return DataKey(self.provider, self.symbol, self.md)
