# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.domain.data.provider import Provider
from avin.workspace.parser import Parser


class DataConfig(msgspec.Struct, frozen=True):
    provider: Provider

    @classmethod
    def from_toml(cls, data: dict[str, object], file: str) -> DataConfig:
        section = Parser.section(data, "data", file)
        raw_provider = Parser.string(section, "data.provider", file)
        provider = Provider.from_key(raw_provider)

        return cls(provider=provider)
