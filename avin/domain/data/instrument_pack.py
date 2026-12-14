# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections import defaultdict
from collections.abc import Iterable, Iterator

from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo


class InstrumentPack:
    def __init__(
        self,
        provider: Provider,
        exchange: Exchange,
        category: Category,
        instruments: Iterable[InstrumentInfo],
    ) -> None:
        items = list(instruments)
        if not items:
            raise ValueError(
                f"InstrumentPack [{provider} {exchange} {category}] "
                "cannot be empty"
            )

        self._provider = provider
        self._exchange = exchange
        self._category = category
        self._instruments: list[InstrumentInfo] = []
        self._seen_iids: set[InstrumentId] = set()

        for instrument in items:
            self.add(instrument)

    def __len__(self) -> int:
        return len(self._instruments)

    def __iter__(self) -> Iterator[InstrumentInfo]:
        return iter(self._instruments)

    def __str__(self) -> str:
        p = self._provider.key()
        e = self._exchange.key()
        c = self._category.key()
        n = len(self)

        return f"InstrumentPack[{p}-{e}-{c}, count={n}]"

    @property
    def provider(self) -> Provider:
        return self._provider

    @property
    def exchange(self) -> Exchange:
        return self._exchange

    @property
    def category(self) -> Category:
        return self._category

    @property
    def instruments(self) -> list[InstrumentInfo]:
        return list(self._instruments)

    def add(self, instrument: InstrumentInfo) -> None:
        if self._provider is not instrument.provider:
            raise ValueError(
                f"Instrument provider mismatch: expected {self._provider}, "
                f"got {instrument.provider}"
            )

        if self._exchange is not instrument.exchange:
            raise ValueError(
                f"Instrument exchange mismatch: expected {self._exchange}, "
                f"got {instrument.exchange}"
            )

        if self._category is not instrument.category:
            raise ValueError(
                f"Instrument category mismatch: expected {self._category}, "
                f"got {instrument.category}"
            )

        if instrument.iid in self._seen_iids:
            raise ValueError(
                f"Duplicate instrument id in pack: {instrument.iid}"
            )

        self._seen_iids.add(instrument.iid)
        self._instruments.append(instrument)

    @classmethod
    def from_instruments(
        cls,
        instruments: Iterable[InstrumentInfo],
    ) -> list[InstrumentPack]:
        grouped: dict[
            tuple[Provider, Exchange, Category],
            list[InstrumentInfo],
        ] = defaultdict(list)

        for info in instruments:
            grouped[(info.provider, info.exchange, info.category)].append(
                info
            )

        return [
            cls(provider, exchange, category, items)
            for (provider, exchange, category), items in grouped.items()
        ]
