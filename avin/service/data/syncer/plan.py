# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

import msgspec

from avin.domain.chrono.day import Day
from avin.domain.chrono.time import Time
from avin.domain.chrono.time_range import TimeRange
from avin.domain.chrono.year import Year
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.symbol import Symbol
from avin.domain.instrument.watchlist import Watchlist
from avin.domain.port.history import HistoryPort
from avin.service.data.helper import collect_symbols
from avin.service.data.syncer.result import DataSyncResult
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadBarTask,
    DownloadTickTask,
    UpdateTask,
)
from avin.service.port.service import PortService
from avin.service.watchlist.service import WatchlistService
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.workspace.data.toml import DataToml, GroupSpec

log = logging.getLogger(__name__)


class GroupPlan(msgspec.Struct, frozen=True):
    name: str
    provider: Provider
    download_bars: tuple[DownloadBarTask, ...]
    download_ticks: tuple[DownloadTickTask, ...]
    updates: tuple[UpdateTask, ...]
    converts: tuple[ConvertTask, ...]


class SyncPlan:
    def __init__(
        self,
        config: DataToml,
        storage: DataStorage,
        port_svc: PortService,
        wl_svc: WatchlistService,
        force: bool,
    ) -> None:
        self._config = config
        self._storage = storage
        self._port_svc = port_svc
        self._wl_svc = wl_svc
        self._force = force
        self._plans: list[GroupPlan] = []

    @property
    def group_plans(self) -> list[GroupPlan]:
        return self._plans

    @property
    def download_bar_tasks(self) -> list[DownloadBarTask]:
        return [task for plan in self._plans for task in plan.download_bars]

    @property
    def download_tick_tasks(self) -> list[DownloadTickTask]:
        return [task for plan in self._plans for task in plan.download_ticks]

    @property
    def update_tasks(self) -> list[UpdateTask]:
        return [task for plan in self._plans for task in plan.updates]

    @property
    def convert_tasks(self) -> list[ConvertTask]:
        return [task for plan in self._plans for task in plan.converts]

    async def build(self) -> None:
        log.info("Building sync plan")
        now = Time.now()

        for spec in self._config.groups:
            port = self._port_svc.history_port(spec.provider)
            await port.connect()
            try:
                group_plan = await self._plan_group(port, spec, now)
                self._plans.append(group_plan)
            finally:
                await port.disconnect()

    def to_status_result(self) -> DataSyncResult:
        return DataSyncResult(
            bars_downloaded=tuple(self.download_bar_tasks),
            ticks_downloaded=tuple(self.download_tick_tasks),
            updated=tuple(self.update_tasks),
            converted=tuple(self.convert_tasks),
            is_status=True,
        )

    async def _plan_group(
        self,
        port: HistoryPort,
        spec: GroupSpec,
        now: Time,
    ) -> GroupPlan:
        log.info(f"Planing group {spec.provider}")
        available = port.available_data
        for rule in spec.download_bar:
            if rule.data not in available:
                raise ValueError(
                    f"Cannot sync {rule.data} for {spec.provider}: "
                    "not supported by provider"
                )

        watchlists = self._load_watchlists(spec)
        symbols = collect_symbols(spec, watchlists)

        dl_bar_tasks: list[DownloadBarTask] = []
        dl_tick_tasks: list[DownloadTickTask] = []
        upd_tasks: list[UpdateTask] = []
        conv_tasks: list[ConvertTask] = []
        for symbol in symbols:
            log.debug(f"Planing symbol {symbol}")

            tasks = await self._plan_bar(port, spec, symbol, now)
            dl_bar_tasks.extend(tasks)

            tasks = await self._plan_tick(port, spec, symbol, now)
            dl_tick_tasks.extend(tasks)

            tasks = await self._plan_update(spec, symbol, now)
            upd_tasks.extend(tasks)

            tasks = await self._plan_convert(port, spec, symbol, now)
            conv_tasks.extend(tasks)

        return GroupPlan(
            name=spec.name,
            provider=spec.provider,
            download_bars=tuple(dl_bar_tasks),
            download_ticks=tuple(dl_tick_tasks),
            updates=tuple(upd_tasks),
            converts=tuple(conv_tasks),
        )

    async def _plan_bar(
        self,
        port: HistoryPort,
        spec: GroupSpec,
        symbol: Symbol,
        now: Time,
    ) -> list[DownloadBarTask]:
        result: list[DownloadBarTask] = []
        provider = spec.provider
        current_year = Year.from_time(now)

        for rule in spec.download_bar:
            md = rule.data
            first_year = rule.begin

            years = await self._target_years(
                port, symbol, md, first_year, current_year
            )
            for y in years:
                task = DownloadBarTask(provider, symbol, md, y)
                if self._need_download(task):
                    result.append(task)

        return result

    async def _plan_tick(
        self,
        port: HistoryPort,
        spec: GroupSpec,
        symbol: Symbol,
        now: Time,
    ) -> list[DownloadTickTask]:
        result: list[DownloadTickTask] = []
        provider = spec.provider
        current_day = Day.from_time(now)

        for rule in spec.download_tick:
            md = rule.data
            first_day = rule.begin

            days = await self._target_days(
                port, symbol, md, first_day, current_day
            )
            for day in days:
                task = DownloadTickTask(provider, symbol, day)
                if self._need_download(task):
                    result.append(task)

        return result

    async def _plan_update(
        self,
        spec: GroupSpec,
        symbol: Symbol,
        now: Time,
    ) -> list[UpdateTask]:
        result: list[UpdateTask] = []
        provider = spec.provider

        for rule in spec.download_bar:
            md = rule.data
            if self._need_update(provider, symbol, md, now):
                result.append(UpdateTask(provider, symbol, md))

        for rule in spec.download_tick:
            md = rule.data
            if self._need_update(provider, symbol, md, now):
                result.append(UpdateTask(provider, symbol, md))

        return result

    async def _plan_convert(
        self,
        port: HistoryPort,
        spec: GroupSpec,
        symbol: Symbol,
        now: Time,
    ) -> list[ConvertTask]:
        result: list[ConvertTask] = []
        provider = spec.provider
        current_year = Year.from_time(now)

        for rule in spec.convert:
            source = rule.source
            target = rule.target

            first_year = spec.first_year(source)
            assert first_year is not None
            years = await self._target_years(
                port, symbol, source, first_year, current_year
            )
            for y in years:
                task = ConvertTask(provider, symbol, source, target, y)
                if self._need_convert(task):
                    result.append(task)

        return result

    async def _target_years(
        self,
        port: HistoryPort,
        symbol: Symbol,
        md: MarketData,
        first_year: Year,
        current_year: Year,
    ) -> list[Year]:
        avail = await port.available_range(symbol, md)
        if avail is None:
            return []

        wanted = TimeRange.from_years(first_year, current_year)
        effective = avail.intersect(wanted)

        return effective.to_years() if effective is not None else []

    async def _target_days(
        self,
        port: HistoryPort,
        symbol: Symbol,
        md: MarketData,
        first_day: Day,
        current_day: Day,
    ) -> list[Day]:
        avail = await port.available_range(symbol, md)
        if avail is None:
            return []

        wanted = TimeRange.from_days(first_day, current_day)
        effective = avail.intersect(wanted)

        return effective.to_days() if effective is not None else []

    def _load_watchlists(self, spec: GroupSpec) -> list[Watchlist]:
        result: list[Watchlist] = []
        for name in spec.watchlist_names:
            wl = self._wl_svc.load(name)
            result.append(wl)

        return result

    def _need_download(
        self,
        task: DownloadBarTask | DownloadTickTask,
    ) -> bool:
        if self._force:
            return True

        return not self._storage.is_exist(task.key)

    def _need_update(
        self,
        provider: Provider,
        symbol: Symbol,
        md: MarketData,
        now: Time,
    ) -> bool:
        if self._force:
            return False

        md_key = DataKey(provider, symbol, md)
        last_t = self._storage.last_time(md_key)
        if last_t is None:
            return False

        if md.is_bar:
            tf = md.to_tf()
            begin = tf.end_frame(last_t)
            return begin < tf.begin_frame(now)

        if md.is_tick:
            begin = Day.from_time(last_t).next()
            return begin < Day.from_time(now)

        raise NotImplementedError(f"{md} not implemented")

    def _need_convert(
        self,
        task: ConvertTask,
    ) -> bool:
        if self._force:
            return True

        if not self._storage.is_exist(task.target_key):
            return True

        # src_last is None - это возможно!
        # Если данные стоят в плане загрузки, первый раз качаются.
        src_last = self._storage.last_time(task.source_key)
        if src_last is None:
            return True

        # dst_last is None - аналогично src_last
        dst_last = self._storage.last_time(task.target_key)
        if dst_last is None:
            return True

        if task.target_md.is_bar:
            target_tf = task.target_md.to_tf()
            return dst_last < target_tf.begin_frame(src_last)

        if task.target_md.is_time_cluster:
            target_tf = task.target_md.to_tf()
            return dst_last < target_tf.begin_frame(src_last)

        raise NotImplementedError("Not implemented")
