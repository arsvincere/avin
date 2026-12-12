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
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.service.gateway.service import GatewayService
from avin.service.instruments.service import InstrumentsService
from avin.storage.instruments import InstrumentsStorage
from avin.workspace.root import Workspace
from tests._factories.instrument import (
    make_iid,
    make_perp_info,
    make_share_info,
    make_spot_info,
)
from tests._fixtures.gateway import FakeGateway
from tests._fixtures.workspace import write_workspace_files


class _StubGatewayService:
    def __init__(self, gates: dict[Provider, FakeGateway]) -> None:
        self._gates = gates

    def history_gate(self, provider: Provider) -> FakeGateway:
        return self._gates[provider]


async def test_instruments_service_cache_lookup_and_search(
    tmp_workspace: Workspace,
    instruments_storage: InstrumentsStorage,
) -> None:
    bybit_gate = FakeGateway(provider=Provider.BYBIT)
    btc_perp = make_perp_info("BTCUSDT", name="Bitcoin Perpetual")
    eth_perp = make_perp_info("ETHUSDT", name="Ethereum Perpetual")
    btc_spot = make_spot_info("BTCUSDT", name="Bitcoin Spot")
    bybit_gate.instruments = [btc_perp, eth_perp, btc_spot]

    gate_svc = _StubGatewayService({Provider.BYBIT: bybit_gate})
    svc = InstrumentsService(
        tmp_workspace,
        instruments_storage,
        cast(GatewayService, gate_svc),
    )

    # Изначально кэш пуст
    assert svc.info().is_empty is True
    with pytest.raises(
        FileNotFoundError, match="No cached instruments found"
    ):
        svc.get_list(Provider.BYBIT)

    # Загрузка по явному провайдеру
    results = await svc.cache(Provider.BYBIT)
    assert len(results) == 1
    assert results[0].total == 3
    assert bybit_gate.connected is True
    assert bybit_gate.disconnected is True

    # get_instrument: из кэша и с диска после сброса in-memory кэша
    assert (
        svc.get_instrument(
            Provider.BYBIT, make_iid("BYBIT.PERPETUAL.BTCUSDT")
        )
        == btc_perp
    )
    svc._cache.clear()
    assert (
        svc.get_instrument(
            Provider.BYBIT, make_iid("BYBIT.PERPETUAL.BTCUSDT")
        )
        == btc_perp
    )

    with pytest.raises(LookupError, match="not found for Bybit"):
        svc.get_instrument(
            Provider.BYBIT, make_iid("BYBIT.PERPETUAL.SOLUSDT")
        )

    # get_list с фильтрами
    assert len(svc.get_list(Provider.BYBIT)) == 3
    assert len(svc.get_list(Provider.BYBIT, Exchange.BYBIT)) == 3
    assert (
        len(svc.get_list(Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL))
        == 2
    )

    # search: пустой запрос, по iid и по name
    assert len(svc.search()) == 3
    assert svc.search("ethusdt") == [eth_perp]
    assert svc.search("bitcoin", category=Category.SPOT) == [btc_spot]

    # info
    info_res = svc.info()
    assert info_res.total_count == 3


async def test_instruments_service_cache_from_manifest_prune_and_delete(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    instruments_storage: InstrumentsStorage,
) -> None:
    Workspace._reset()
    write_workspace_files(
        tmp_path,
        data_toml='[bybit]\ninstruments = ["BYBIT.PERPETUAL.BTCUSDT"]\n',
    )
    monkeypatch.setenv("AVIN_WORKSPACE", str(tmp_path))
    wsp = Workspace.open()

    try:
        bybit_gate = FakeGateway(provider=Provider.BYBIT)
        bybit_gate.instruments = [make_perp_info("BTCUSDT")]

        tbank_gate = FakeGateway(provider=Provider.TBANK)
        tbank_gate.instruments = [make_share_info("SBER")]

        gate_svc = _StubGatewayService(
            {Provider.BYBIT: bybit_gate, Provider.TBANK: tbank_gate}
        )
        svc = InstrumentsService(
            wsp,
            instruments_storage,
            cast(GatewayService, gate_svc),
        )

        # Кэшируем TBANK вручную, затем запускаем cache() без аргументов
        # (возьмёт только BYBIT из data.toml)
        await svc.cache(Provider.TBANK)
        results = await svc.cache()
        assert [r.provider for r in results] == [Provider.BYBIT]

        # prune удалит TBANK, так как его нет в data.toml
        prune_res = svc.prune()
        assert prune_res.removed == (Provider.TBANK,)
        assert svc.prune().is_empty is True

        # delete по провайдеру и полный delete()
        del_bybit = svc.delete(Provider.BYBIT)
        assert del_bybit.deleted is True
        assert svc.delete(Provider.BYBIT).deleted is False

        await svc.cache(Provider.BYBIT)
        del_all = svc.delete()
        assert del_all.deleted is True
        assert svc.info().is_empty is True
    finally:
        Workspace._reset()
