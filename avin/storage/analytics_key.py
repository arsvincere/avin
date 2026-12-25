# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import msgspec

from avin.domain.data.data_kind import DataKind
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.symbol import Symbol


class AnalyticsKey(msgspec.Struct, frozen=True):
    provider: Provider | None = None
    symbol: Symbol | None = None
    md: MarketData | None = None
    name: str | None = None
    kind: DataKind | None = None

    def __post_init__(self) -> None:
        if self.symbol is not None and self.provider is None:
            raise ValueError("Cannot specify 'symbol' without 'provider'")

        if self.md is not None and self.symbol is None:
            raise ValueError("Cannot specify 'md' without 'symbol'")

        if self.name is not None and self.md is None:
            raise ValueError("Cannot specify 'name' without 'md'")

        if self.name is not None:
            if len(self.name) == 0:
                raise ValueError("Analytics 'name' cannot be empty")

            parts = self.name.split(".")
            if any(not p or "/" in p or "\\" in p for p in parts):
                raise ValueError(
                    f"Invalid analytics name '{self.name}': "
                    "must be dot-separated without empty parts or slashes"
                )

        if self.kind is not None and self.name is None:
            raise ValueError("Cannot specify 'kind' without 'name'")

    def __str__(self) -> str:
        return str(self.path())

    @property
    def is_file(self) -> bool:
        return self.kind is not None

    @property
    def is_dir(self) -> bool:
        return not self.is_file

    def path(self) -> Path:
        if self.provider is None:
            return Path("")

        p = Path(self.provider.key())

        if self.symbol is not None:
            p = (
                p
                / self.symbol.exchange.key()
                / self.symbol.category.key()
                / self.symbol.ticker.key()
            )

        if self.md is not None:
            p = p / self.md.key()

        if self.name is not None:
            p = p / Path(*self.name.split("."))

        if self.kind is not None:
            p = p.with_suffix(f".{self.kind}")

        return p
