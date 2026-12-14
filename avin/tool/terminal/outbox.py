# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import contextlib
import queue
from collections.abc import Callable, Iterator
from typing import Any

from avin.core.bus import Bus
from avin.core.types import unpack_types
from avin.domain.event.account import AccountEvent
from avin.domain.event.any import AnyEvent
from avin.domain.event.chart import ChartEvent
from avin.domain.event.indicator import IndicatorEvent
from avin.domain.event.instrument import InstrumentEvent
from avin.domain.event.order import OrderEvent
from avin.domain.event.position import PositionEvent
from avin.domain.event.session import SessionEvent
from avin.tool.terminal.session import TerminalSession


class TerminalOutbox:
    def __init__(self, bus: Bus, session: TerminalSession) -> None:
        self._bus = bus
        self._session = session
        self._queue: queue.SimpleQueue[AnyEvent] = queue.SimpleQueue()
        self._closed = True

    @property
    def is_empty(self) -> bool:
        return self._queue.empty()

    @property
    def is_closed(self) -> bool:
        return self._closed

    def start(self, notify_cb: Callable[[], None]) -> None:
        if not self._closed:
            return

        self._notify_cb = notify_cb

        for event_type in _DIRECT_TYPES:
            self._bus.subscribe(event_type, self.send_event)

        for event_type in _CHART_TYPES:
            self._bus.subscribe(event_type, self._on_chart_event)

        self._closed = False

    def stop(self) -> None:
        if self._closed:
            return

        self._closed = True
        for event_type in _DIRECT_TYPES:
            with contextlib.suppress(LookupError):
                self._bus.unsubscribe(event_type, self.send_event)

        for event_type in _CHART_TYPES:
            with contextlib.suppress(LookupError):
                self._bus.unsubscribe(event_type, self._on_chart_event)

    def clear(self) -> None:
        while not self._queue.empty():
            with contextlib.suppress(queue.Empty):
                self._queue.get_nowait()

    def send_event(self, event: AnyEvent) -> None:
        if self._closed:
            return

        self._queue.put_nowait(event)

    def drain_events(self) -> Iterator[AnyEvent]:
        while not self._queue.empty():
            with contextlib.suppress(queue.Empty):
                yield self._queue.get_nowait()

    def flush(self) -> None:
        if not self._queue.empty() and self._notify_cb is not None:
            self._notify_cb()

    def _on_chart_event(self, event: ChartEvent) -> None:
        if self._session.is_active_chart_event(event):
            self.send_event(event)


_DIRECT_TYPES: tuple[type[Any], ...] = (
    *unpack_types(AccountEvent),
    *unpack_types(IndicatorEvent),
    *unpack_types(InstrumentEvent),
    *unpack_types(OrderEvent),
    *unpack_types(PositionEvent),
    *unpack_types(SessionEvent),
)
_CHART_TYPES: tuple[type[Any], ...] = unpack_types(ChartEvent)
