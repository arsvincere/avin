# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import contextlib
import logging
import threading
from collections.abc import Callable

import uvloop

from avin.runtime.context import Context
from avin.runtime.kernel import Kernel
from avin.runtime.state.facade import State
from avin.tool.terminal.inbox import TerminalInbox
from avin.tool.terminal.outbox import TerminalOutbox
from avin.tool.terminal.session import TerminalSession
from avin.workspace.terminal.session import TerminalSessionData

log = logging.getLogger(__name__)


class TerminalActor:
    def __init__(
        self,
        ctx: Context,
        session_data: TerminalSessionData,
    ) -> None:
        self._ctx = ctx

        self._kernel = Kernel(
            ctx=self._ctx,
            venue=session_data.venue,
        )
        self._session = TerminalSession.build(
            data=session_data,
            ctx=self._ctx,
            bus=self._kernel.bus,
            state=self._kernel.state,
            spawn=self._kernel.spawn,
        )
        self._inbox = TerminalInbox()
        self._outbox = TerminalOutbox(self._kernel.bus, self._session)

        # sys
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._ready = threading.Event()

    @property
    def inbox(self) -> TerminalInbox:
        return self._inbox

    @property
    def outbox(self) -> TerminalOutbox:
        return self._outbox

    @property
    def session(self) -> TerminalSession:
        return self._session

    @property
    def state(self) -> State:
        return self._kernel.state

    def start(self, notify_cb: Callable[[], None]) -> None:
        if self._thread is not None and self._thread.is_alive():
            return

        self._outbox.clear()
        self._outbox.start(notify_cb)

        self._ready.clear()
        self._thread = threading.Thread(
            target=uvloop.run,
            args=(self._run(),),
            name="avin-terminal",
            daemon=True,
        )
        self._thread.start()
        self._ready.wait()

    def stop(self) -> None:
        if self._loop is None or self._thread is None:
            return

        self._kernel.stop()
        self._thread.join(timeout=5.0)
        self._thread = None
        self._loop = None

    async def _run(self) -> None:
        loop = asyncio.get_running_loop()
        self._loop = loop
        self._inbox.start(loop)

        pump_inbox_task: asyncio.Task[None] | None = None
        try:
            await self._kernel.start(
                on_started=self._session.activate_current
            )
            self._ready.set()

            pump_inbox_task = asyncio.create_task(self._pump_inbox())
            await self._kernel.run_loop(on_step=self._outbox.flush)

        except Exception as exc:
            log.exception("Terminal kernel failed")
            raise NotImplementedError(
                "Kernel crash recovery is not implemented"
            ) from exc

        finally:
            self._inbox.stop()
            if pump_inbox_task is not None:
                pump_inbox_task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await pump_inbox_task
            await self._kernel.shutdown()
            self._outbox.stop()
            self._ready.set()

    async def _pump_inbox(self) -> None:
        while not self._inbox.is_closed:
            cmd = await self._inbox.recv()
            self._kernel.send_command(cmd)
            for next_cmd in self._inbox.drain_commands():
                self._kernel.send_command(next_cmd)
