# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec

from avin.core.fmt import Align, format_int, format_table
from avin.service.data.syncer.task import (
    ConvertBarTask,
    DownloadBarTask,
    DownloadTickTask,
    UpdateTask,
)


class DataSyncResult(msgspec.Struct, frozen=True):
    bars_downloaded: tuple[DownloadBarTask, ...]
    ticks_downloaded: tuple[DownloadTickTask, ...]
    updated: tuple[UpdateTask, ...]
    converted: tuple[ConvertBarTask, ...]
    is_status: bool = False

    @property
    def is_empty(self) -> bool:
        return not (
            self.bars_downloaded
            or self.ticks_downloaded
            or self.updated
            or self.converted
        )

    @property
    def total(self) -> int:
        return (
            len(self.bars_downloaded)
            + len(self.ticks_downloaded)
            + len(self.updated)
            + len(self.converted)
        )

    def report(self) -> str:
        if self.is_empty:
            return "Everything is up to date."

        labels = (
            (
                ("To download bars", self.bars_downloaded),
                ("To download ticks", self.ticks_downloaded),
                ("To update", self.updated),
                ("To convert", self.converted),
            )
            if self.is_status
            else (
                ("Bars downloaded", self.bars_downloaded),
                ("Ticks downloaded", self.ticks_downloaded),
                ("Updated", self.updated),
                ("Converted", self.converted),
            )
        )

        headers = ("Action", "Tasks")
        aligns: tuple[Align, ...] = ("left", "right")
        rows = [
            (label, format_int(len(tasks)))
            for label, tasks in labels
            if tasks
        ]
        summary_label = (
            "Total planned:" if self.is_status else "Total synced:"
        )
        summary = (summary_label, f"{format_int(self.total)} tasks")

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )
