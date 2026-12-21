# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum


class GateMode(enum.Flag):
    HISTORY = enum.auto()
    STREAM = enum.auto()
    EXEC = enum.auto()
