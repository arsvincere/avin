# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import contextlib
import logging
import queue
from collections.abc import Callable, Iterator

from avin.core.bus import Bus
from avin.core.msg import (
    SystemMessage,
)
from avin.core.types import unpack_types
from avin.domain.event.any import AnyEvent

log = logging.getLogger(__name__)


class Outbox:
    def __init__(self, bus: Bus) -> None:
        self._bus = bus
        self._queue: queue.SimpleQueue[AnyEvent] = queue.SimpleQueue()
        self._notify_cb: Callable[[], None] | None = None
        # self._filter = EventFilter.allow_all()
        self._active = False

    # @property
    # def filter(self) -> EventFilter:
    #     return self._filter

    # def set_filter(self, filter) -> None: ...

    def __iter__(self) -> Iterator[AnyEvent]:
        while not self._queue.empty():
            with contextlib.suppress(queue.Empty):
                yield self._queue.get_nowait()

    def start(self, notify_cb: Callable[[], None]) -> None:
        log.debug("Outbox.start()")
        assert not self._active

        self._notify_cb = notify_cb

        for event in unpack_types(AnyEvent):
            self._bus.subscribe(event, self.push)

        for msg in unpack_types(SystemMessage):
            self._bus.register(msg, self._on_system)

        self._active = True

    def stop(self) -> None:
        log.debug("Outbox.stop()")
        if not self._active:
            return

        self._active = False

        for event in unpack_types(AnyEvent):
            self._bus.unsubscribe(event, self.push)

        for msg in unpack_types(SystemMessage):
            self._bus.unregister(msg)

    def push(self, event: AnyEvent) -> None:
        log.debug(f"Outbox: {event}")
        if not self._active:
            return

        self._queue.put_nowait(event)

    def flush(self) -> None:
        if not self._queue.empty():
            assert self._notify_cb is not None
            self._notify_cb()

    def _on_system(self, msg: SystemMessage) -> None:
        self.push(msg)
        self.flush()
