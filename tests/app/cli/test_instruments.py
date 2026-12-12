# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import avin.app.cli.main as main_mod
import pytest
from avin.app.cli.main import cli
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from click.testing import CliRunner
from tests._factories.instrument import make_perp_info, make_share_info


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture(autouse=True)
def _use_tmp_workspace(tmp_workspace: object) -> None:
    pass


@pytest.fixture
def mock_instruments_service(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    svc = MagicMock()
    svc.info.return_value.report.return_value = "INFO INSTRUMENTS REPORT"
    svc.prune.return_value.report.return_value = "PRUNE INSTRUMENTS REPORT"
    svc.delete.return_value.report.return_value = "DELETE INSTRUMENTS REPORT"

    cache_item = MagicMock()
    cache_item.report.return_value = "CACHE ITEM REPORT"
    svc.cache = AsyncMock(return_value=[cache_item])

    facade_mock = MagicMock(instruments=svc)
    monkeypatch.setattr(
        main_mod,
        "Context",
        lambda ws: MagicMock(wsp=ws, svc=facade_mock),
    )
    return svc


def test_instruments_cache_single_all_and_empty(
    runner: CliRunner, mock_instruments_service: MagicMock
) -> None:
    res_single = runner.invoke(cli, ["instruments", "cache", "-p", "bybit"])
    assert res_single.exit_code == 0
    assert "Caching instruments for Bybit..." in res_single.output
    assert "CACHE ITEM REPORT" in res_single.output
    mock_instruments_service.cache.assert_awaited_once_with(Provider.BYBIT)

    mock_instruments_service.cache.return_value = []
    res_empty = runner.invoke(cli, ["instruments", "cache"])
    assert res_empty.exit_code == 0
    assert (
        "Caching instruments for configured providers..." in res_empty.output
    )
    assert "No providers configured in data.toml." in res_empty.output


def test_instruments_info(
    runner: CliRunner, mock_instruments_service: MagicMock
) -> None:
    res_all = runner.invoke(cli, ["instruments", "info"])
    assert res_all.exit_code == 0
    assert "INFO INSTRUMENTS REPORT" in res_all.output
    mock_instruments_service.info.assert_called_once_with()


def test_instruments_list_and_limit(
    runner: CliRunner, mock_instruments_service: MagicMock
) -> None:
    mock_instruments_service.get_list.return_value = [
        make_perp_info("BTCUSDT"),
        make_perp_info("ETHUSDT"),
    ]

    res = runner.invoke(
        cli,
        [
            "instruments",
            "list",
            "-p",
            "bybit",
            "-e",
            "bybit",
            "-c",
            "perpetual",
            "-l",
            "1",
        ],
    )
    assert res.exit_code == 0
    assert res.output.strip().splitlines() == [
        "BYBIT.PERPETUAL.BTCUSDT",
        "... (1 of 2)",
    ]
    mock_instruments_service.get_list.assert_called_once_with(
        Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )


def test_instruments_search(
    runner: CliRunner, mock_instruments_service: MagicMock
) -> None:
    mock_instruments_service.search.return_value = [
        make_share_info("SBER", name="Sberbank")
    ]

    res = runner.invoke(cli, ["instruments", "search", "sber", "-p", "tbank"])
    assert res.exit_code == 0
    assert res.output.strip() == "T-Bank: MOEX.SHARE.SBER (Sberbank)"
    mock_instruments_service.search.assert_called_once_with(
        "sber", Provider.TBANK, None, None
    )

    mock_instruments_service.search.return_value = []
    res_empty = runner.invoke(cli, ["instruments", "search", "unknown"])
    assert res_empty.exit_code == 0
    assert "No instruments matching 'unknown'." in res_empty.output


def test_instruments_prune_and_delete(
    runner: CliRunner, mock_instruments_service: MagicMock
) -> None:
    res_prune = runner.invoke(cli, ["instruments", "prune"])
    assert res_prune.exit_code == 0
    assert "PRUNE INSTRUMENTS REPORT" in res_prune.output
    mock_instruments_service.prune.assert_called_once_with()

    res_abort = runner.invoke(
        cli, ["instruments", "delete", "-p", "bybit"], input="n\n"
    )
    assert res_abort.exit_code != 0
    mock_instruments_service.delete.assert_not_called()

    res_del = runner.invoke(cli, ["instruments", "delete", "-Y"])
    assert res_del.exit_code == 0
    assert "DELETE INSTRUMENTS REPORT" in res_del.output
    mock_instruments_service.delete.assert_called_once_with(None)
