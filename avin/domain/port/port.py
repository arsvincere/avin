# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Protocol

from avin.domain.port.exec import ExecPort
from avin.domain.port.history import HistoryPort
from avin.domain.port.stream import StreamPort


class Port(HistoryPort, StreamPort, ExecPort, Protocol): ...
