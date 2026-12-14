# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.domain.chrono.timeframe import TimeFrame
from avin.domain.command.port import SubBars, SubBook, SubTicks
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId

type BarSubKey = tuple[InstrumentId, TimeFrame]


class SubscriptionState:
    def __init__(self) -> None:
        # key -> active (True = active on gate, False = desired)
        self._bars: dict[BarSubKey, bool] = {}
        self._ticks: dict[InstrumentId, bool] = {}
        self._books: dict[InstrumentId, tuple[int, bool]] = {}

    # ── Bars ────────────────────────────────────────────────────────────────

    def is_bars_exist(self, iid: InstrumentId, tf: TimeFrame) -> bool:
        return (iid, tf) in self._bars

    def is_bars_active(self, iid: InstrumentId, tf: TimeFrame) -> bool:
        return self._bars.get((iid, tf), False)

    def set_bars(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        active: bool,
    ) -> None:
        self._bars[(iid, tf)] = active

    def remove_bars(self, iid: InstrumentId, tf: TimeFrame) -> None:
        self._bars.pop((iid, tf), None)

    def pending_bars(self, provider: Provider) -> list[SubBars]:
        return [
            SubBars(iid, tf)
            for (iid, tf), active in self._bars.items()
            if not active and iid.provider is provider
        ]

    # ── Ticks ───────────────────────────────────────────────────────────────

    def is_ticks_exist(self, iid: InstrumentId) -> bool:
        return iid in self._ticks

    def is_ticks_active(self, iid: InstrumentId) -> bool:
        return self._ticks.get(iid, False)

    def set_ticks(
        self,
        iid: InstrumentId,
        active: bool,
    ) -> None:
        self._ticks[iid] = active

    def remove_ticks(self, iid: InstrumentId) -> None:
        self._ticks.pop(iid, None)

    def pending_ticks(self, provider: Provider) -> list[SubTicks]:
        return [
            SubTicks(iid)
            for iid, active in self._ticks.items()
            if not active and iid.provider is provider
        ]

    # ── Books ───────────────────────────────────────────────────────────────

    def is_book_exist(self, iid: InstrumentId) -> bool:
        return iid in self._books

    def is_book_active(self, iid: InstrumentId) -> bool:
        entry = self._books.get(iid)
        return entry[1] if entry is not None else False

    def set_book(
        self,
        iid: InstrumentId,
        depth: int,
        active: bool,
    ) -> None:
        if depth <= 0:
            raise ValueError(f"Book depth must be positive, got {depth}")

        self._books[iid] = (depth, active)

    def remove_book(self, iid: InstrumentId) -> None:
        self._books.pop(iid, None)

    def pending_books(self, provider: Provider) -> list[SubBook]:
        return [
            SubBook(iid, depth)
            for iid, (depth, active) in self._books.items()
            if not active and iid.provider is provider
        ]

    # ── Lifecycle ───────────────────────────────────────────────────────────

    def reset_active(self, provider: Provider) -> None:
        for key, active in self._bars.items():
            if active and key[0].provider is provider:
                self._bars[key] = False

        for iid, active in self._ticks.items():
            if active and iid.provider is provider:
                self._ticks[iid] = False

        for iid, (depth, active) in self._books.items():
            if active and iid.provider is provider:
                self._books[iid] = (depth, False)

    def clear(self) -> None:
        self._bars.clear()
        self._ticks.clear()
        self._books.clear()
