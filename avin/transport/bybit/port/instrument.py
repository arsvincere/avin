# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.symbol import Symbol
from avin.domain.port.cache import InstrumentsCache
from avin.transport.bybit.outbound._mapper import OutMapper
from avin.transport.bybit.wire.http import BybitHttp

log = logging.getLogger(__name__)


class BybitInstrument:
    def __init__(
        self,
        http: BybitHttp,
        cache: InstrumentsCache | None,
    ) -> None:
        self._http = http
        self._cache = cache

    async def update_cache(self) -> None:
        provider = Provider.BYBIT
        if self._cache is not None and not self._cache.is_fresh(provider):
            infos = await self.fetch_instruments()
            self._cache.save_instruments(provider, infos)

    async def fetch_instruments(self) -> list[InstrumentInfo]:
        spots = await self._fetch_spot_instruments()
        perps = await self._fetch_perp_instruments()

        return [*spots, *perps]

    async def fetch_info(self, symbol: Symbol) -> InstrumentInfo | None:
        if self._cache is not None:
            iid = InstrumentId(Provider.BYBIT, symbol)
            try:
                return self._cache.get_info(iid)
            except LookupError:
                pass

        bybit_cat = OutMapper.category(symbol.category)
        resp = await self._http.fetch_instruments(
            category=bybit_cat,
            ticker=str(symbol.ticker),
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
