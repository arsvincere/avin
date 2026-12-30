# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.core.fmt import (
    Align,
    format_file_size,
    format_int,
    format_table,
    format_years,
)
from avin.domain.chrono.year import Year
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.symbol import Symbol
from avin.storage.data_key import DataKey


class DataPruneResult(msgspec.Struct, frozen=True):
    removed: tuple[tuple[DataKey, int], ...]

    def __post_init__(self) -> None:
        for key, size in self.removed:
            if not key.is_file:
                raise ValueError(f"Expected file DataKey, got '{key}'")
            if size < 0:
                raise ValueError(f"'size' must be >= 0, got {size}")

    @property
    def is_empty(self) -> bool:
        return not self.removed

    @property
    def total_files(self) -> int:
        return len(self.removed)

    @property
    def total_size(self) -> int:
        return sum(size for _, size in self.removed)

    def report(self) -> str:
        if self.is_empty:
            return "Nothing to prune."

        grouped: dict[
            tuple[Provider, Symbol, MarketData],
            list[tuple[Year, int]],
        ] = {}
        for key, size in self.removed:
            provider, symbol, md = key.as_provider_symbol_md()
            assert key.year is not None
            group_key = (provider, symbol, md)
            grouped.setdefault(group_key, []).append((key.year, size))

        headers = ("Provider", "Instrument", "Data", "Years", "Size")
        aligns: tuple[Align, ...] = ("left", "left", "left", "left", "right")
        rows: list[tuple[str, str, str, str, str]] = []
        for (provider, symbol, md), entries in grouped.items():
            years = sorted({y.value for y, _ in entries})
            group_size = sum(s for _, s in entries)
            rows.append(
                (
                    str(provider),
                    str(symbol),
                    str(md),
                    format_years(years),
                    format_file_size(group_size),
                )
            )

        summary = (
            "Total removed:",
            f"{format_int(self.total_files)} files "
            f"({format_file_size(self.total_size)})",
        )

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )
