# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterable

from avin.gateway.protocol import HistoryGate
from avin.service.data.converter import DataConverter
from avin.service.data.downloader import DataDownloader
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)
from avin.service.data.updater import DataUpdater
from avin.storage.data import DataStorage


class DownloadStep:
    def __init__(self, storage: DataStorage) -> None:
        self._storage = storage

    async def apply(
        self,
        gate: HistoryGate,
        tasks: Iterable[DownloadTask],
    ) -> list[DownloadTask]:
        downloader = DataDownloader(self._storage, gate)
        done: list[DownloadTask] = []
        for task in tasks:
            res = await downloader.download(task.iid, task.md, task.year)
            if not res.is_empty:
                done.append(task)

        return done


class UpdateStep:
    def __init__(self, storage: DataStorage) -> None:
        self._storage = storage

    async def apply(
        self,
        gate: HistoryGate,
        tasks: Iterable[UpdateTask],
    ) -> list[UpdateTask]:
        updater = DataUpdater(self._storage, gate)
        done: list[UpdateTask] = []
        for task in tasks:
            res = await updater.update(task.md_key)
            if not res.is_empty:
                done.append(task)

        return done


class ConvertStep:
    def __init__(self, storage: DataStorage) -> None:
        self._converter = DataConverter(storage)

    def apply(self, tasks: Iterable[ConvertTask]) -> list[ConvertTask]:
        done: list[ConvertTask] = []
        for task in tasks:
            res = self._converter.convert(
                task.provider,
                task.iid,
                task.source_md,
                task.target_md,
                task.year,
            )
            if not res.is_empty:
                done.append(task)

        return done
