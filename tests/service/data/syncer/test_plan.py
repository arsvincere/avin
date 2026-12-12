# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.day import Day
from avin.domain.time.time import DAY, HOUR, Time
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.data.syncer.plan import SyncPlan
from avin.service.df import DfMapper
from avin.service.gateway.service import GatewayService
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from tests._factories.instrument import make_iid
from tests._factories.market import make_bar, make_tick
from tests._factories.time import make_range
from tests._fixtures.gateway import FakeGateway
from tests._fixtures.workspace import make_data_toml


class _StubGatewayService:
    def __init__(self, gate: FakeGateway) -> None:
        self._gate = gate

    def history_gate(self, provider: Provider) -> FakeGateway:
        return self._gate


async def test_sync_plan_unsupported_md_and_empty_range(
    tmp_path: Path, data_storage: DataStorage
) -> None:
    gate = FakeGateway(provider=Provider.BYBIT)
    gate.data_set = {MarketData.BAR_1H}
    gate_svc = cast(GatewayService, _StubGatewayService(gate))

    manifest = make_data_toml(tmp_path, download=["bar_1m"])
    with pytest.raises(ValueError, match="Cannot sync Bar 1M for Bybit"):
        await SyncPlan.build(manifest, data_storage, gate_svc)

    # Когда биржа возвращает available_range = None -> задач 0
    gate.data_set = {MarketData.BAR_1H}
    gate.default_range = None
    manifest_ok = make_data_toml(tmp_path, download=["bar_1h"])
    plan = await SyncPlan.build(manifest_ok, data_storage, gate_svc)
    assert plan.download_tasks == ()
    assert plan.update_tasks == ()
    assert plan.convert_tasks == ()


async def test_sync_plan_downloads_updates_converts_and_force(
    tmp_path: Path, data_storage: DataStorage
) -> None:
    gate = FakeGateway(provider=Provider.BYBIT)
    iid = make_iid("BYBIT.PERPETUAL.BTCUSDT")
    current_year = Year.from_time(Time.now())

    gate.default_range = make_range(
        f"{current_year.value}-01-01 00:00:00",
        f"{current_year.value}-12-31 23:00:00",
    )
    gate_svc = cast(GatewayService, _StubGatewayService(gate))

    manifest = make_data_toml(
        tmp_path,
        bars_first_year=current_year.value,
        ticks_first_year=current_year.value,
        download=["bar_1h", "tick"],
        convert=[("bar_1h", "bar_4h")],
    )

    # 1. На пустом storage планирует download и convert,
    # но НЕ update (данных ещё нет)
    plan_initial = await SyncPlan.build(manifest, data_storage, gate_svc)
    assert len(plan_initial.download_tasks) == 2
    assert len(plan_initial.update_tasks) == 0
    assert len(plan_initial.convert_tasks) == 1
    status_res = plan_initial.to_status_result()
    assert status_res.is_status is True
    assert status_res.total == 3

    # 2. Сохраняем устаревшие 1H и TICK,
    # и устаревший 4H -> планируются update и convert
    now_hour = TimeFrame.H1.begin_frame(Time.now())
    old_bar_t = Time(now_hour.ts - 5 * HOUR)
    older_4h_t = Time(TimeFrame.H4.begin_frame(old_bar_t).ts - 4 * HOUR)

    data_storage.save_file(
        DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, current_year),
        DfMapper.from_bars([make_bar(old_bar_t)]),
    )
    data_storage.save_file(
        DataKey(Provider.BYBIT, iid, MarketData.BAR_4H, current_year),
        DfMapper.from_bars([make_bar(older_4h_t)]),
    )

    today_begin = Day.from_time(Time.now()).begin
    d_old = Day(Time(today_begin.ts - 2 * DAY))
    data_storage.save_file(
        DataKey(Provider.BYBIT, iid, MarketData.TICK, d_old.year, d_old),
        DfMapper.from_ticks([make_tick(Time(d_old.begin.ts + HOUR))]),
    )

    plan_incremental = await SyncPlan.build(manifest, data_storage, gate_svc)
    assert plan_incremental.download_tasks == ()
    assert len(plan_incremental.update_tasks) == 2
    assert len(plan_incremental.convert_tasks) == 1

    # 3. Если 4H уже синхронизирован с 1H -> convert не нужен
    data_storage.save_file(
        DataKey(Provider.BYBIT, iid, MarketData.BAR_4H, current_year),
        DfMapper.from_bars([make_bar(TimeFrame.H4.begin_frame(old_bar_t))]),
    )
    plan_synced_conv = await SyncPlan.build(manifest, data_storage, gate_svc)
    assert plan_synced_conv.convert_tasks == ()

    # 4. В режиме force=True планируются только
    # download и convert (без update)
    plan_force = await SyncPlan.build(
        manifest, data_storage, gate_svc, force=True
    )
    assert len(plan_force.download_tasks) == 2
    assert plan_force.update_tasks == ()
    assert len(plan_force.convert_tasks) == 1
