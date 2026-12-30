# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Protocol

from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo


class InstrumentsCache(Protocol):
    def get_info(self, iid: InstrumentId) -> InstrumentInfo: ...
    def is_fresh(self, provider: Provider) -> bool: ...
    def save_instruments(
        self,
        provider: Provider,
        infos: list[InstrumentInfo],
    ) -> None: ...
