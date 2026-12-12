# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Sequence

import msgspec

from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.day import Day
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.year import Year
from avin.gateway.protocol import HistoryGate
from avin.service.data.syncer.result import DataSyncResult
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)
from avin.service.gateway.service import GatewayService
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.workspace.data.toml import DataToml, ProviderConfig


class ProviderPlan(msgspec.Struct, frozen=True):
    provider: Provider
    downloads: tuple[DownloadTask, ...]
    updates: tuple[UpdateTask, ...]
    converts: tuple[ConvertTask, ...]


class SyncPlan:
    def __init__(self, plans: Sequence[ProviderPlan]) -> None:
        self._plans = tuple(plans)

    @property
    def plans(self) -> tuple[ProviderPlan, ...]:
        return self._plans

    @property
    def download_tasks(self) -> tuple[DownloadTask, ...]:
        return tuple(t for p in self._plans for t in p.downloads)

    @property
    def update_tasks(self) -> tuple[UpdateTask, ...]:
        return tuple(t for p in self._plans for t in p.updates)

    @property
    def convert_tasks(self) -> tuple[ConvertTask, ...]:
        return tuple(t for p in self._plans for t in p.converts)

    def to_status_result(self) -> DataSyncResult:
        return DataSyncResult(
            downloaded=self.download_tasks,
            updated=self.update_tasks,
            converted=self.convert_tasks,
            is_status=True,
        )

    @classmethod
    async def build(
        cls,
        manifest: DataToml,
        storage: DataStorage,
        gateway_service: GatewayService,
        force: bool = False,
    ) -> SyncPlan:
        now = Time.now()
        current_year = Year.from_time(now)
        plans: list[ProviderPlan] = []

        for cfg in manifest.configs:
            gate = gateway_service.history_gate(cfg.provider)
            await gate.connect()
            try:
                plan = await _plan_provider(
                    cfg=cfg,
                    gate=gate,
                    storage=storage,
                    now=now,
                    current_year=current_year,
                    force=force,
                )
                plans.append(plan)
            finally:
                await gate.disconnect()

        return cls(plans)


async def _plan_provider(
    cfg: ProviderConfig,
    gate: HistoryGate,
    storage: DataStorage,
    now: Time,
    current_year: Year,
    force: bool,
) -> ProviderPlan:
    available = await gate.available_data()
    for md in cfg.download:
        if md not in available:
            raise ValueError(
                f"Cannot sync {md} for {cfg.provider}: "
                "not supported by provider"
            )

    downloads: list[DownloadTask] = []
    updates: list[UpdateTask] = []
    converts: list[ConvertTask] = []

    for iid in cfg.instruments:
        await _plan_downloads(
            iid=iid,
            cfg=cfg,
            gate=gate,
            storage=storage,
            now=now,
            current_year=current_year,
            force=force,
            downloads=downloads,
            updates=updates,
        )
        await _plan_converts(
            iid=iid,
            cfg=cfg,
            gate=gate,
            storage=storage,
            current_year=current_year,
            force=force,
            converts=converts,
        )

    return ProviderPlan(
        provider=cfg.provider,
        downloads=tuple(downloads),
        updates=tuple(updates),
        converts=tuple(converts),
    )


async def _plan_downloads(
    iid: InstrumentId,
    cfg: ProviderConfig,
    gate: HistoryGate,
    storage: DataStorage,
    now: Time,
    current_year: Year,
    force: bool,
    downloads: list[DownloadTask],
    updates: list[UpdateTask],
) -> None:
    provider = cfg.provider
    for md in cfg.download:
        first_year = cfg.first_year(md)
        assert first_year is not None

        years = await _target_years(gate, iid, md, first_year, current_year)
        for y in years:
            task = DownloadTask(provider, iid, md, y)
            if _need_download(storage, task, force):
                downloads.append(task)

        if _need_update(storage, provider, iid, md, now, force):
            updates.append(UpdateTask(provider, iid, md))


async def _plan_converts(
    iid: InstrumentId,
    cfg: ProviderConfig,
    gate: HistoryGate,
    storage: DataStorage,
    current_year: Year,
    force: bool,
    converts: list[ConvertTask],
) -> None:
    provider = cfg.provider
    for source, target in cfg.convert:
        first_year = cfg.first_year(source)
        assert first_year is not None

        years = await _target_years(
            gate, iid, source, first_year, current_year
        )
        for y in years:
            task = ConvertTask(provider, iid, source, target, y)
            if _need_convert(storage, task, force):
                converts.append(task)


def _need_download(
    storage: DataStorage,
    task: DownloadTask,
    force: bool,
) -> bool:
    if force:
        return True

    return not storage.is_exist(task.key)


def _need_update(
    storage: DataStorage,
    provider: Provider,
    iid: InstrumentId,
    md: MarketData,
    now: Time,
    force: bool,
) -> bool:
    if force:
        return False

    md_key = DataKey(provider, iid, md)
    last_t = storage.last_time(md_key)
    if last_t is None:
        return False

    if md.is_bar:
        tf = md.to_tf()
        return tf.end_frame(last_t) < tf.begin_frame(now)

    return Day.from_time(last_t).next().begin < Day.from_time(now).begin


def _need_convert(
    storage: DataStorage,
    task: ConvertTask,
    force: bool,
) -> bool:
    if force:
        return True

    if not storage.is_exist(task.target_key):
        return True

    src_last = storage.last_time(task.source_key)
    dst_last = storage.last_time(task.target_key)
    assert src_last is not None
    assert dst_last is not None

    target_tf = task.target_md.to_tf()
    return dst_last < target_tf.begin_frame(src_last)


async def _target_years(
    gate: HistoryGate,
    iid: InstrumentId,
    md: MarketData,
    first_year: Year,
    current_year: Year,
) -> list[Year]:
    avail = await gate.available_range(iid, md)
    if avail is None:
        return []

    wanted = TimeRange.from_years(first_year, current_year)
    effective = avail.intersect(wanted)

    return effective.to_years() if effective is not None else []
