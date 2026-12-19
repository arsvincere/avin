# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Iterator
from typing import Protocol

from avin.domain.command.any import AnyCommand


class CommandSink(Protocol):
    def send_command(self, cmd: AnyCommand) -> None: ...


class CommandSource(Protocol):
    def drain_commands(self) -> Iterator[AnyCommand]: ...
