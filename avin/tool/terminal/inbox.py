# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Iterator

from avin.domain.command.any import AnyCommand


class TerminalInbox:
    def __init__(self) -> None:
        self._queue: asyncio.Queue[AnyCommand] = asyncio.Queue()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._closed = True

    @property
    def is_closed(self) -> bool:
        return self._closed

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        self.clear()
        self._loop = loop
        self._closed = False

    def stop(self) -> None:
        if self._closed:
            raise RuntimeError("TerminalInbox is already closed")

        self._closed = True

    def clear(self) -> None:
        while not self._queue.empty():
            with contextlib.suppress(asyncio.QueueEmpty):
                self._queue.get_nowait()

    def send_command(self, cmd: AnyCommand) -> None:
        if self._closed:
            raise RuntimeError("TerminalInbox is closed")

        assert self._loop is not None
        self._loop.call_soon_threadsafe(self._queue.put_nowait, cmd)

    def drain_commands(self) -> Iterator[AnyCommand]:
        while not self._queue.empty():
            with contextlib.suppress(asyncio.QueueEmpty):
                yield self._queue.get_nowait()

    async def recv(self) -> AnyCommand:
        if self._closed:
            raise RuntimeError("TerminalInbox is closed")

        return await self._queue.get()
