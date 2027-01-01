# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.workspace.parser import Parser


class LiveConfig(msgspec.Struct, frozen=True):
    max_cached_assets: int

    @classmethod
    def from_toml(cls, data: dict[str, object], file: str) -> LiveConfig:
        section = Parser.section(data, "live", file)
        max_cached_assets = Parser.integer(
            section,
            "live.max_cached_assets",
            file,
            min_val=1,
        )

        return cls(max_cached_assets=max_cached_assets)
