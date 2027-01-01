# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
from collections.abc import Callable, Iterator

from avin.domain.command.any import AnyCommand
from avin.domain.event.any import AnyEvent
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

    def start(self, notify_cb: Callable[[], None]) -> None:
        self._host.start(notify_cb)

    def stop(self) -> None:
        self._host.stop()

    def send_command(self, cmd: AnyCommand) -> None:
        return self._host.send_command(cmd)

    def drain_events(self) -> Iterator[AnyEvent]:
        return self._host.drain_events()
