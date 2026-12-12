# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.core.fmt import (
    Align,
    format_file_size,
    format_int,
    format_table,
    format_years,
)
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.data.tick_pack import TickPack
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.year import Year
from avin.storage.data_key import DataKey

type DataPack = BarPack | TickPack


class DataInfoResult(msgspec.Struct, frozen=True):
    items: tuple[tuple[DataKey, int], ...]

    def __post_init__(self) -> None:
        for key, size in self.items:
            if not key.is_file:
                raise ValueError(f"Expected file DataKey, got '{key}'")

            if size < 0:
                raise ValueError(f"'size' must be >= 0, got {size}")

    @property
    def is_empty(self) -> bool:
        return not self.items

    @property
    def total_files(self) -> int:
        return len(self.items)

    @property
    def total_size(self) -> int:
        return sum(size for _, size in self.items)

    def report(self) -> str:
        if self.is_empty:
            return "No market data found."

        grouped: dict[
            tuple[Provider, InstrumentId, MarketData],
            list[tuple[Year, int]],
        ] = {}
        for key, size in self.items:
            provider, iid, md = key.as_provider_iid_md()
            assert key.year is not None
            group_key = (provider, iid, md)
            grouped.setdefault(group_key, []).append((key.year, size))

        headers = ("Provider", "Instrument", "Data", "Years", "Size")
        aligns: tuple[Align, ...] = ("left", "left", "left", "left", "right")
        rows: list[tuple[str, str, str, str, str]] = []
        for (provider, iid, md), entries in grouped.items():
            years = [y.value for y, _ in entries]
            group_size = sum(s for _, s in entries)
            rows.append(
                (
                    str(provider),
                    str(iid),
                    str(md),
                    format_years(years),
                    format_file_size(group_size),
                )
            )

        summary = (
            "Total:",
            f"{format_int(self.total_files)} files "
            f"({format_file_size(self.total_size)})",
        )

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


class DataDownloadResult(msgspec.Struct, frozen=True):
    provider: Provider
    iid: InstrumentId
    md: MarketData
    packs: tuple[DataPack, ...]

    @property
    def is_empty(self) -> bool:
        return not self.packs

    @property
    def total(self) -> int:
        return sum(len(pack) for pack in self.packs)

    def report(self) -> str:
        if self.is_empty:
            return (
                f"No {self.md} data found for {self.iid} ({self.provider})."
            )

        period_col = "Day" if self.md is MarketData.TICK else "Year"
        count_col = "Ticks" if self.md is MarketData.TICK else "Bars"
        headers = (period_col, "MarketData", count_col)
        aligns: tuple[Align, ...] = ("left", "left", "right")
        rows = [
            (
                str(pack.day)
                if isinstance(pack, TickPack)
                else str(pack.year),
                str(self.md),
                format_int(len(pack)),
            )
            for pack in self.packs
        ]
        summary = ("Total downloaded:", format_int(self.total))

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


class DataConvertResult(msgspec.Struct, frozen=True):
    provider: Provider
    iid: InstrumentId
    source: MarketData
    target: MarketData
    items: tuple[tuple[Year, int], ...]

    def __post_init__(self) -> None:
        for _year, count in self.items:
            if count <= 0:
                raise ValueError(f"'count' must be > 0, got {count}")

    @property
    def is_empty(self) -> bool:
        return not self.items

    @property
    def total(self) -> int:
        return sum(count for _, count in self.items)

    def report(self) -> str:
        if self.is_empty:
            return (
                f"No {self.source} data found to convert for "
                f"{self.iid} ({self.provider})."
            )

        headers = ("Year", "Source", "Target", "Bars")
        aligns: tuple[Align, ...] = ("left", "left", "left", "right")
        rows = [
            (
                str(year),
                str(self.source),
                str(self.target),
                format_int(count),
            )
            for year, count in self.items
        ]
        summary = ("Total converted:", format_int(self.total))

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


class DataUpdateItem(msgspec.Struct, frozen=True):
    provider: Provider
    iid: InstrumentId
    md: MarketData
    period: str
    count: int


class DataUpdateResult(msgspec.Struct, frozen=True):
    items: tuple[DataUpdateItem, ...]

    @property
    def is_empty(self) -> bool:
        return not self.items

    @property
    def instruments_count(self) -> int:
        return len({(item.provider, item.iid) for item in self.items})

    @property
    def total(self) -> int:
        return sum(item.count for item in self.items)

    def report(self) -> str:
        if self.is_empty:
            return "All market data is up to date."

        headers = ("Provider", "Instrument", "Data", "Period", "Records")
        aligns: tuple[Align, ...] = ("left", "left", "left", "left", "right")
        rows = [
            (
                str(item.provider),
                str(item.iid),
                str(item.md),
                item.period,
                format_int(item.count),
            )
            for item in self.items
        ]
        summary = (
            "Total updated:",
            f"{format_int(self.instruments_count)} instruments "
            f"({format_int(self.total)} records)",
        )

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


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
            tuple[Provider, InstrumentId, MarketData],
            list[tuple[Year, int]],
        ] = {}
        for key, size in self.removed:
            provider, iid, md = key.as_provider_iid_md()
            assert key.year is not None
            group_key = (provider, iid, md)
            grouped.setdefault(group_key, []).append((key.year, size))

        headers = ("Provider", "Instrument", "Data", "Years", "Size")
        aligns: tuple[Align, ...] = ("left", "left", "left", "left", "right")
        rows: list[tuple[str, str, str, str, str]] = []
        for (provider, iid, md), entries in grouped.items():
            years = [y.value for y, _ in entries]
            group_size = sum(s for _, s in entries)
            rows.append(
                (
                    str(provider),
                    str(iid),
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


class DataDeleteResult(msgspec.Struct, frozen=True):
    key: DataKey
    deleted: bool

    def report(self) -> str:
        if self.deleted:
            return f"Deleted market data: {self.key}"

        return f"No market data found: {self.key}"
