# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
from collections.abc import Iterable

from avin.domain.port.history import HistoryPort
from avin.service.data.converter.bar import BarConverter
from avin.service.data.converter.tick import TickConverter
from avin.service.data.downloader import DataDownloader
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadBarTask,
    DownloadTickTask,
    UpdateTask,
)
from avin.service.data.updater import DataUpdater
from avin.storage.data import DataStorage

log = logging.getLogger(__name__)


class DownloadStep:
    def __init__(self, storage: DataStorage) -> None:
        self._storage = storage

    async def bar(
        self,
        port: HistoryPort,
        tasks: Iterable[DownloadBarTask],
    ) -> list[DownloadBarTask]:
        downloader = DataDownloader(self._storage, port)
        done: list[DownloadBarTask] = []
        for task in tasks:
            log.info(f"Download {task.symbol.ticker} {task.md} {task.year}")
            res = await downloader.download_bar(
                task.symbol, task.md, task.year
            )
            if not res.is_empty:
                done.append(task)

        return done

    async def tick(
        self,
        port: HistoryPort,
        tasks: Iterable[DownloadTickTask],
    ) -> list[DownloadTickTask]:
        downloader = DataDownloader(self._storage, port)
        done: list[DownloadTickTask] = []
        for task in tasks:
            log.info(f"Download ticks {task.symbol.ticker} {task.day}")
            res = await downloader.download_tick_day(task.symbol, task.day)
            if not res.is_empty:
                done.append(task)

        return done


class UpdateStep:
    def __init__(self, storage: DataStorage) -> None:
        self._storage = storage

    async def apply(
        self,
        gate: HistoryPort,
        tasks: Iterable[UpdateTask],
    ) -> list[UpdateTask]:
        updater = DataUpdater(self._storage, gate)
        done: list[UpdateTask] = []
        for task in tasks:
            log.info(f"Update {task.symbol.ticker} {task.md}")
            res = await updater.update(task.md_key)
            if not res.is_empty:
                done.append(task)

        return done


class ConvertStep:
    def __init__(self, storage: DataStorage) -> None:
        self._bar_converter = BarConverter(storage)
        self._tick_converter = TickConverter(storage)

    def apply(self, tasks: Iterable[ConvertTask]) -> list[ConvertTask]:
        done: list[ConvertTask] = []
        for task in tasks:
            log.info(
                f"Convert {task.symbol.ticker}: "
                f"{task.source_md} -> {task.target_md}"
            )
            if task.source_md.is_bar:
                res = self._bar_converter.convert_bar(
                    task.provider,
                    task.symbol,
                    task.source_md,
                    task.target_md,
                    task.year,
                )
                if not res.is_empty:
                    done.append(task)
                continue

            if task.source_md.is_tick:
                res = self._tick_converter.convert_tick(
                    task.provider,
                    task.symbol,
                    task.target_md,
                    task.year,
                )
                if not res.is_empty:
                    done.append(task)
                continue

            raise NotImplementedError()

        return done
