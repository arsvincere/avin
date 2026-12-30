# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.service.data.syncer.plan import GroupPlan, SyncPlan
from avin.service.data.syncer.result import DataSyncResult
from avin.service.data.syncer.step import (
    ConvertStep,
    DownloadStep,
    UpdateStep,
)
from avin.service.data.syncer.task import (
    ConvertBarTask,
    DownloadBarTask,
    DownloadTickTask,
    UpdateTask,
)
from avin.service.port.service import PortService
from avin.service.watchlist.service import WatchlistService
from avin.storage.data import DataStorage
from avin.workspace.data.toml import DataToml

log = logging.getLogger(__name__)


class DataSyncer:
    def __init__(
        self,
        storage: DataStorage,
        port_service: PortService,
        watchlist_service: WatchlistService,
    ) -> None:
        self._storage = storage
        self._port_svc = port_service
        self._watchlist_svc = watchlist_service
        self._download = DownloadStep(storage)
        self._update = UpdateStep(storage)
        self._convert = ConvertStep(storage)

        self._done_download_bars: list[DownloadBarTask] = []
        self._done_download_ticks: list[DownloadTickTask] = []
        self._done_updates: list[UpdateTask] = []
        self._done_converts: list[ConvertBarTask] = []

    async def sync(
        self,
        manifest: DataToml,
        force: bool,
        status: bool,
    ) -> DataSyncResult:
        sync_plan = SyncPlan(
            manifest,
            self._storage,
            self._port_svc,
            self._watchlist_svc,
            force=force,
        )

        await sync_plan.build()
        if status:
            return sync_plan.to_status_result()

        try:
            for plan in sync_plan.group_plans:
                log.info(f"Apply plan for group {plan.provider}")
                await self._apply_group_plan(plan)

            return DataSyncResult(
                bars_downloaded=tuple(self._done_download_bars),
                ticks_downloaded=tuple(self._done_download_ticks),
                updated=tuple(self._done_updates),
                converted=tuple(self._done_converts),
                is_status=False,
            )
        finally:
            self.clear()

    async def _apply_group_plan(self, plan: GroupPlan) -> None:
        port = self._port_svc.history_port(plan.provider)
        await port.connect()
        try:
            done_bar = await self._download.bar(port, plan.download_bars)
            self._done_download_bars.extend(done_bar)

            done_tick = await self._download.tick(port, plan.download_ticks)
            self._done_download_ticks.extend(done_tick)

            done_upd = await self._update.apply(port, plan.updates)
            self._done_updates.extend(done_upd)
        finally:
            await port.disconnect()

        done_conv = self._convert.apply(plan.converts)
        self._done_converts.extend(done_conv)

    def clear(self) -> None:
        self._done_download_bars.clear()
        self._done_download_ticks.clear()
        self._done_updates.clear()
        self._done_converts.clear()
