# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import asyncio
import logging

from avin.domain.command.any import AnyCommand
from avin.domain.command.protocol import CommandSink

log = logging.getLogger(__name__)


class Inbox:
    def __init__(self, command_sink: CommandSink) -> None:
        self._command_sink: CommandSink = command_sink
        self._loop: asyncio.AbstractEventLoop | None = None
        self._active = False

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        log.debug("Inbox.start()")
        assert not self._active
        assert self._loop is None

        self._loop = loop
        self._active = True

    def stop(self) -> None:
        log.debug("Inbox.stop()")
        if not self._active:
            return

        self._active = False

    def send_command(self, cmd: AnyCommand) -> None:
        log.debug(f"Inbox: {cmd}")
        assert self._loop is not None

        if not self._active:
            log.warning(f"Inbox is closed, command ignored: {cmd}")
            return

        self._loop.call_soon_threadsafe(self._command_sink.send_command, cmd)
