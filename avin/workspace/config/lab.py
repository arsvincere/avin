# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.workspace.parser import Parser


class LabConfig(msgspec.Struct, frozen=True):
    @classmethod
    def from_toml(cls, data: dict[str, object], file: str) -> LabConfig:
        _section = Parser.section(data, "lab", file)

        return cls()
