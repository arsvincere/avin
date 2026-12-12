# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.core.fmt import Align, format_file_size, format_int, format_table
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.provider import Provider
from avin.storage.instruments_key import InstrumentsKey


class InstrumentCacheResult(msgspec.Struct, frozen=True):
    provider: Provider
    packs: tuple[InstrumentPack, ...]

    def __post_init__(self) -> None:
        if not self.packs:
            raise ValueError(
                f"InstrumentCacheResult [{self.provider}] "
                "packs cannot be empty"
            )

        for pack in self.packs:
            if pack.provider is not self.provider:
                raise ValueError(
                    f"Pack provider mismatch: expected {self.provider}, "
                    f"got {pack.provider}"
                )

    @property
    def total(self) -> int:
        return sum(len(pack) for pack in self.packs)

    def report(self) -> str:
        headers = ("Exchange", "Category", "Instruments")
        aligns: tuple[Align, ...] = ("left", "left", "right")
        rows = [
            (
                str(pack.exchange),
                str(pack.category),
                format_int(len(pack)),
            )
            for pack in self.packs
        ]
        summary = ("Total cached:", format_int(self.total))

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


class InstrumentInfoResult(msgspec.Struct, frozen=True):
    items: tuple[tuple[InstrumentsKey, int, int], ...]

    def __post_init__(self) -> None:
        for key, count, size in self.items:
            if not key.is_file:
                raise ValueError(f"Expected file InstrumentsKey, got '{key}'")

            if count <= 0:
                raise ValueError(f"'count' must be > 0, got {count}")

            if size < 0:
                raise ValueError(f"'size' must be >= 0, got {size}")

    @property
    def is_empty(self) -> bool:
        return not self.items

    @property
    def total_count(self) -> int:
        return sum(count for _, count, _ in self.items)

    @property
    def total_size(self) -> int:
        return sum(size for _, _, size in self.items)

    def report(self) -> str:
        if self.is_empty:
            return "No cached instruments found."

        headers = ("Provider", "Exchange", "Category", "Instruments", "Size")
        aligns: tuple[Align, ...] = ("left", "left", "left", "right", "right")
        rows = [
            (
                str(key.provider),
                str(key.exchange),
                str(key.category),
                format_int(count),
                format_file_size(size),
            )
            for key, count, size in self.items
        ]
        summary = (
            "Total:",
            f"{format_int(self.total_count)} "
            f"({format_file_size(self.total_size)})",
        )

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


class InstrumentPruneResult(msgspec.Struct, frozen=True):
    removed: tuple[Provider, ...]

    @property
    def is_empty(self) -> bool:
        return not self.removed

    def report(self) -> str:
        if self.is_empty:
            return "Nothing to prune."

        names = ", ".join(str(p) for p in self.removed)

        return f"Pruned cached instruments for: {names}."


class InstrumentDeleteResult(msgspec.Struct, frozen=True):
    key: InstrumentsKey
    deleted: bool

    def report(self) -> str:
        if self.deleted:
            return f"Deleted cached instruments: {self.key}"

        return f"No cached instruments found: {self.key}"
