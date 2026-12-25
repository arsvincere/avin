# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path
from typing import cast

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.data.service import DataService
from avin.service.df import DfMapper
from avin.service.gateway.service import GatewayService
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.workspace.root import Workspace
from tests._factories.instrument import make_symbol
from tests._factories.market import make_bars
from tests._factories.time import make_range
from tests._fixtures.gateway import FakeGateway
from tests._fixtures.workspace import write_workspace_files


class _StubGatewayService:
    def __init__(self, gates: dict[Provider, FakeGateway]) -> None:
        self._gates = gates

    def history_gate(self, provider: Provider) -> FakeGateway:
        return self._gates[provider]


async def test_data_service_operations(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    data_storage: DataStorage,
) -> None:
    Workspace._reset()
    write_workspace_files(
        tmp_path,
        data_toml=(
            '[bybit]\ninstruments = ["BYBIT.PERPETUAL.BTCUSDT"]\n'
            "[bybit.download]\nbars_first_year = 2026\n"
            'data = ["bar_1h"]\n'
        ),
    )
    monkeypatch.setenv("AVIN_WORKSPACE", str(tmp_path))
    wsp = Workspace.open()

    try:
        symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")
        gate = FakeGateway(provider=Provider.BYBIT)
        gate.default_range = make_range(
            "2026-01-01 00:00:00", "2026-01-01 02:00:00"
        )
        gate.bars = make_bars(2, start="2026-01-01 00:00:00", tf=TimeFrame.H1)

        gate_svc = _StubGatewayService({Provider.BYBIT: gate})
        svc = DataService(wsp, data_storage, cast(GatewayService, gate_svc))

        # info на пустом хранилище
        assert svc.info().is_empty is True

        # download
        dl_res = await svc.download(Provider.BYBIT, symbol, MarketData.BAR_1H)
        assert dl_res.total == 2
        assert svc.info().total_files == 1

        # update без provider, но с symbol/md -> ошибка
        with pytest.raises(
            ValueError,
            match="Cannot specify 'symbol' or 'md' without 'provider'",
        ):
            await svc.update(symbol=symbol)

        # update по всем сохранённым провайдерам
        upd_res = await svc.update()
        assert upd_res.is_empty is True

        # sync(status=True) -> всё уже скачано и актуально
        sync_res = await svc.sync(status=True)
        assert sync_res.is_status is True

        # convert на несуществующем 1M -> пустой результат
        conv_res = svc.convert(
            Provider.BYBIT, symbol, MarketData.BAR_1M, MarketData.BAR_5M
        )
        assert conv_res.is_empty is True

        # Добавляем данные неразрешённого в data.toml
        # провайдера TBANK -> prune удалит их
        tbank_symbol = make_symbol("MOEX.SHARE.SBER")
        data_storage.save_file(
            DataKey(Provider.TBANK, tbank_symbol, MarketData.BAR_1H, Year(2026)),
            DfMapper.from_bars(gate.bars),
        )
        prune_res = svc.prune()
        assert prune_res.total_files == 1
        assert data_storage.is_exist(DataKey(Provider.TBANK)) is False

        # delete
        del_res = svc.delete(Provider.BYBIT, symbol, MarketData.BAR_1H)
        assert del_res.deleted is True
        assert (
            svc.delete(Provider.BYBIT, symbol, MarketData.BAR_1H).deleted
            is False
        )
    finally:
        Workspace._reset()
