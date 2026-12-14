# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Callable

from avin.domain.command.protocol import CommandSink
from avin.domain.event.protocol import EventSource
from avin.runtime.context import Context
from avin.tool.terminal.actor import TerminalActor
from avin.workspace.terminal.session import TerminalSessionData


class Terminal:
    def __init__(
        self,
        ctx: Context,
        session_data: TerminalSessionData | None = None,
    ) -> None:
        if session_data is None:
            session_data = TerminalSessionData.default()

        self._ctx = ctx
        self._actor = TerminalActor(ctx, session_data)

    @property
    def inbox(self) -> CommandSink:
        return self._actor.inbox

    @property
    def outbox(self) -> EventSource:
        return self._actor.outbox

    def start(self, notify_cb: Callable[[], None]) -> None:
        self._actor.start(notify_cb)

    def stop(self) -> None:
        session_data = self._actor.stop()
        self._ctx.svc.terminal.save(session_data)
