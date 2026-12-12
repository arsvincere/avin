# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path
from typing import cast

from avin.domain.data.provider import Provider
from avin.domain.time.time import HOUR, Time
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.data.syncer.syncer import DataSyncer
from avin.service.gateway.service import GatewayService
from avin.storage.data import DataStorage
from tests._factories.market import make_bar
from tests._factories.time import make_range
from tests._fixtures.gateway import FakeGateway
from tests._fixtures.workspace import make_data_toml


class _StubGatewayService:
    def __init__(self, gate: FakeGateway) -> None:
        self._gate = gate

    def history_gate(self, provider: Provider) -> FakeGateway:
        return self._gate


async def test_data_syncer_status_and_execute(
    tmp_path: Path, data_storage: DataStorage
) -> None:
    gate = FakeGateway(provider=Provider.BYBIT)
    current_year = Year.from_time(Time.now())

    now_hour = TimeFrame.H1.begin_frame(Time.now())
    old_t = Time(now_hour.ts - 2 * HOUR)
    new_t = Time(now_hour.ts - HOUR)

    gate.default_range = make_range(old_t, Time(now_hour.ts + HOUR))
    gate.bars = [make_bar(old_t)]

    gate_svc = cast(GatewayService, _StubGatewayService(gate))
    syncer = DataSyncer(data_storage, gate_svc)
    manifest = make_data_toml(
        tmp_path,
        bars_first_year=current_year.value,
        download=["bar_1h"],
    )

    # 1. status=True только планирует, но не скачивает
    status_res = await syncer.sync(manifest, force=False, status=True)
    assert status_res.is_status is True
    assert len(status_res.downloaded) == 1
    assert data_storage.keys() == []

    # 2. Реальный sync скачивает 2026 год
    dl_res = await syncer.sync(manifest, force=False, status=False)
    assert dl_res.is_status is False
    assert len(dl_res.downloaded) == 1
    assert dl_res.updated == ()

    # 3. Повторный sync после появления нового часа выполняет update
    gate.bars = [make_bar(old_t), make_bar(new_t)]
    upd_res = await syncer.sync(manifest, force=False, status=False)
    assert upd_res.downloaded == ()
    assert len(upd_res.updated) == 1
