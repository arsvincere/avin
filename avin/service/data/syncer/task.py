# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.year import Year
from avin.storage.data_key import DataKey


class DownloadTask(msgspec.Struct, frozen=True):
    provider: Provider
    iid: InstrumentId
    md: MarketData
    year: Year

    @property
    def key(self) -> DataKey:
        return DataKey(self.provider, self.iid, self.md, self.year)


class UpdateTask(msgspec.Struct, frozen=True):
    provider: Provider
    iid: InstrumentId
    md: MarketData

    @property
    def md_key(self) -> DataKey:
        return DataKey(self.provider, self.iid, self.md)


class ConvertTask(msgspec.Struct, frozen=True):
    provider: Provider
    iid: InstrumentId
    source_md: MarketData
    target_md: MarketData
    year: Year

    @property
    def source_key(self) -> DataKey:
        return DataKey(self.provider, self.iid, self.source_md, self.year)

    @property
    def target_key(self) -> DataKey:
        return DataKey(self.provider, self.iid, self.target_md, self.year)
