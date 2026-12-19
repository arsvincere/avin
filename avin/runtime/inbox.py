# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import logging

from avin.domain.command.any import AnyCommand
from avin.domain.command.protocol import CommandSink

log = logging.getLogger(__name__)


class Inbox:
    def __init__(self, sink: CommandSink) -> None:
        self._sink: CommandSink = sink
        self._loop: asyncio.AbstractEventLoop | None = None
        self._active = False

    @property
    def is_active(self) -> bool:
        return self._active

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        if self._active:
            raise RuntimeError("Inbox is already started")

        self._loop = loop
        self._active = True

    def stop(self) -> None:
        if not self._active:
            raise RuntimeError("Inbox is already stopped")

        self._active = False

    def send_command(self, cmd: AnyCommand) -> None:
        log.debug(f"Inbox: {cmd}")
        if not self._active:
            raise RuntimeError("Inbox is closed")

        assert self._loop is not None
        self._loop.call_soon_threadsafe(self._sink.send_command, cmd)
