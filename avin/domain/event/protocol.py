# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Iterator
from typing import Protocol

from avin.domain.event.any import AnyEvent


class EventSink(Protocol):
    def send_event(self, event: AnyEvent) -> None: ...


class EventSource(Protocol):
    def drain_events(self) -> Iterator[AnyEvent]: ...
