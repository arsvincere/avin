# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
from collections.abc import Callable

from avin.domain.command.protocol import CommandSink
from avin.domain.event.protocol import EventSource
from avin.runtime.context import Context
from avin.runtime.host import Host
from avin.runtime.mode import RunMode

log = logging.getLogger(__name__)


class LiveNode:
    def __init__(
        self,
        ctx: Context,
    ) -> None:
        assert ctx.mode is RunMode.LIVE
        self._host = Host(ctx)

    @property
    def inbox(self) -> CommandSink:
        return self._host.inbox

    @property
    def outbox(self) -> EventSource:
        return self._host.outbox

    def start(self, notify_cb: Callable[[], None]) -> None:
        self._host.start(notify_cb)

    def stop(self) -> None:
        self._host.stop()
