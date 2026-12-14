# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum


class PortMode(enum.Flag):
    HISTORY = enum.auto()
    STREAM = enum.auto()
    EXEC = enum.auto()
