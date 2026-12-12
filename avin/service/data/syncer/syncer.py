# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.service.data.syncer.plan import ProviderPlan, SyncPlan
from avin.service.data.syncer.result import DataSyncResult
from avin.service.data.syncer.step import (
    ConvertStep,
    DownloadStep,
    UpdateStep,
)
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)
from avin.service.gateway.service import GatewayService
from avin.storage.data import DataStorage
from avin.workspace.data.toml import DataToml


class DataSyncer:
    def __init__(
        self,
        storage: DataStorage,
        gateway_service: GatewayService,
    ) -> None:
        self._storage = storage
        self._gate_svc = gateway_service
        self._download = DownloadStep(storage)
        self._update = UpdateStep(storage)
        self._convert = ConvertStep(storage)

    async def sync(
        self,
        manifest: DataToml,
        force: bool,
        status: bool,
    ) -> DataSyncResult:
        plan = await SyncPlan.build(
            manifest,
            self._storage,
            self._gate_svc,
            force=force,
        )
        if status:
            return plan.to_status_result()

        done_download: list[DownloadTask] = []
        done_update: list[UpdateTask] = []
        done_convert: list[ConvertTask] = []

        for p_plan in plan.plans:
            dl, up, conv = await self._apply_provider_plan(p_plan)
            done_download.extend(dl)
            done_update.extend(up)
            done_convert.extend(conv)

        return DataSyncResult(
            downloaded=tuple(done_download),
            updated=tuple(done_update),
            converted=tuple(done_convert),
            is_status=False,
        )

    async def _apply_provider_plan(
        self, plan: ProviderPlan
    ) -> tuple[list[DownloadTask], list[UpdateTask], list[ConvertTask]]:
        dl: list[DownloadTask] = []
        upd: list[UpdateTask] = []

        if plan.downloads or plan.updates:
            gate = self._gate_svc.history_gate(plan.provider)
            await gate.connect()
            try:
                if plan.downloads:
                    dl = await self._download.apply(gate, plan.downloads)
                if plan.updates:
                    upd = await self._update.apply(gate, plan.updates)
            finally:
                await gate.disconnect()

        conv = self._convert.apply(plan.converts) if plan.converts else []

        return dl, upd, conv
