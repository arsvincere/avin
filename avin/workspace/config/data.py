# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.core.file import FileFormat
from avin.workspace.parser import Parser


class DataConfig(msgspec.Struct, frozen=True):
    format: FileFormat

    @classmethod
    def from_toml(cls, data: dict[str, object], file: str) -> DataConfig:
        section = Parser.section(data, "data", file)

        raw_format = Parser.string(section, "data.format", file)
        format = FileFormat.from_key(raw_format)
        if format is not FileFormat.PARQUET:
            raise NotImplementedError()

        return cls(format=format)
