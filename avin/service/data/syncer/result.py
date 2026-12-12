# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.core.fmt import Align, format_int, format_table
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)


class DataSyncResult(msgspec.Struct, frozen=True):
    downloaded: tuple[DownloadTask, ...]
    updated: tuple[UpdateTask, ...]
    converted: tuple[ConvertTask, ...]
    is_status: bool = False

    @property
    def is_empty(self) -> bool:
        return not (self.downloaded or self.updated or self.converted)

    @property
    def total(self) -> int:
        return len(self.downloaded) + len(self.updated) + len(self.converted)

    def report(self) -> str:
        if self.is_empty:
            return "Everything is up to date."

        labels = (
            (
                ("To download", self.downloaded),
                ("To update", self.updated),
                ("To convert", self.converted),
            )
            if self.is_status
            else (
                ("Downloaded", self.downloaded),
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
