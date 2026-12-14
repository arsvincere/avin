# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.workspace.parser import Parser

_LOG_LEVELS = ("off", "critical", "error", "warning", "info", "debug")


class LogConfig(msgspec.Struct, frozen=True):
    level: str
    history: int

    def __post_init__(self) -> None:
        if self.level not in _LOG_LEVELS:
            raise ValueError(
                f"Invalid 'log.level': {self.level!r}. "
                f"Available: {', '.join(_LOG_LEVELS)}"
            )

        if self.history < 0:
            raise ValueError(
                f"Invalid 'log.history': expected >= 0, got {self.history}"
            )

    @classmethod
    def from_toml(cls, data: dict[str, object], file: str) -> LogConfig:
        section = Parser.section(data, "log", file)
        raw_level = Parser.string(section, "log.level", file)
        history = Parser.integer(section, "log.history", file, min_val=0)

        return cls(level=raw_level.lower(), history=history)
