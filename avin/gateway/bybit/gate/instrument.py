# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.gateway.bybit.outbound._mapper import OutMapper
from avin.gateway.bybit.transport.http import BybitHttp

log = logging.getLogger(__name__)


class BybitInstrument:
    def __init__(self, http: BybitHttp) -> None:
        self._http = http

    async def fetch_instruments(self) -> list[InstrumentInfo]:
        spots = await self._fetch_spot_instruments()
        perps = await self._fetch_perp_instruments()

        return [*spots, *perps]

    async def fetch_info(self, iid: InstrumentId) -> InstrumentInfo | None:
        bybit_cat = OutMapper.category(iid.category)
        resp = await self._http.fetch_instruments(
            category=bybit_cat,
            symbol=str(iid.ticker),
        )
        items = resp.to_instruments()

        return items[0] if items else None

    async def _fetch_spot_instruments(self) -> list[InstrumentInfo]:
        bybit_cat = OutMapper.category(Category.SPOT)
        resp = await self._http.fetch_instruments(category=bybit_cat)

        return resp.to_instruments()

    async def _fetch_perp_instruments(self) -> list[InstrumentInfo]:
        bybit_cat = OutMapper.category(Category.PERPETUAL)
        items: list[InstrumentInfo] = []
        cursor = ""

        while True:
            resp = await self._http.fetch_instruments(
                category=bybit_cat,
                cursor=cursor,
                limit=_INSTRUMENT_LIMIT,
            )
            items.extend(resp.to_instruments())
            cursor = resp.next_page_cursor
            if not cursor:
                break

        return items


_INSTRUMENT_LIMIT = 1000
