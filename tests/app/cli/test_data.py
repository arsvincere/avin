# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import avin.app.cli.data as data_mod
import avin.app.cli.main as main_mod
import pytest
from avin.app.cli.main import cli
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.year import Year
from click.testing import CliRunner
from tests._factories.instrument import make_iid


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture(autouse=True)
def _use_tmp_workspace(tmp_workspace: object) -> None:
    pass


@pytest.fixture
def mock_data_service(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    svc = MagicMock()
    svc.info.return_value.report.return_value = "INFO REPORT"
    svc.convert.return_value.report.return_value = "CONVERT REPORT"
    svc.delete.return_value.report.return_value = "DELETE REPORT"
    svc.prune.return_value.report.return_value = "PRUNE REPORT"

    dl_res = MagicMock()
    dl_res.report.return_value = "DOWNLOAD REPORT"
    svc.download = AsyncMock(return_value=dl_res)

    upd_res = MagicMock()
    upd_res.report.return_value = "UPDATE REPORT"
    svc.update = AsyncMock(return_value=upd_res)

    sync_res = MagicMock()
    sync_res.report.return_value = "SYNC REPORT"
    svc.sync = AsyncMock(return_value=sync_res)

    facade_mock = MagicMock(data=svc)
    monkeypatch.setattr(
        main_mod,
        "Context",
        lambda ws: MagicMock(wsp=ws, svc=facade_mock),
    )
    return svc


# info -----------------------------------------------------------------------


def test_info_all_and_by_provider(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    res = runner.invoke(cli, ["data", "info"])
    assert res.exit_code == 0
    assert "INFO REPORT" in res.output
    mock_data_service.info.assert_called_once_with(None)

    res_bybit = runner.invoke(cli, ["data", "info", "-p", "bybit"])
    assert res_bybit.exit_code == 0
    mock_data_service.info.assert_called_with(Provider.BYBIT)


# download -------------------------------------------------------------------


def test_download_all_years_and_specific_year(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    iid = make_iid("BYBIT.PERPETUAL.BTCUSDT")

    res = runner.invoke(
        cli,
        [
            "data",
            "download",
            "-p",
            "bybit",
            "-i",
            "bybit.perpetual.btcusdt",
            "-d",
            "bar_1h",
        ],
    )
    assert res.exit_code == 0
    assert (
        "Downloading Bar 1H for BYBIT.PERPETUAL.BTCUSDT (Bybit)" in res.output
    )
    assert "DOWNLOAD REPORT" in res.output
    mock_data_service.download.assert_awaited_once_with(
        Provider.BYBIT, iid, MarketData.BAR_1H, None
    )

    res_year = runner.invoke(
        cli,
        [
            "data",
            "download",
            "-p",
            "bybit",
            "-i",
            "bybit.perpetual.btcusdt",
            "-d",
            "bar_1h",
            "-y",
            "2025",
        ],
    )
    assert res_year.exit_code == 0
    mock_data_service.download.assert_awaited_with(
        Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025)
    )


# convert --------------------------------------------------------------------


def test_convert_all_years_and_specific_year(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    iid = make_iid("BYBIT.PERPETUAL.BTCUSDT")

    res = runner.invoke(
        cli,
        [
            "data",
            "convert",
            "-p",
            "bybit",
            "-i",
            "bybit.perpetual.btcusdt",
            "-d",
            "bar_1m",
            "-t",
            "bar_5m",
        ],
    )
    assert res.exit_code == 0
    assert "Converting Bar 1M -> Bar 5M" in res.output
    assert "CONVERT REPORT" in res.output
    mock_data_service.convert.assert_called_once_with(
        Provider.BYBIT, iid, MarketData.BAR_1M, MarketData.BAR_5M, None
    )

    res_year = runner.invoke(
        cli,
        [
            "data",
            "convert",
            "-p",
            "bybit",
            "-i",
            "bybit.perpetual.btcusdt",
            "-d",
            "bar_1m",
            "-t",
            "bar_5m",
            "-y",
            "2024",
        ],
    )
    assert res_year.exit_code == 0
    mock_data_service.convert.assert_called_with(
        Provider.BYBIT, iid, MarketData.BAR_1M, MarketData.BAR_5M, Year(2024)
    )


# update ---------------------------------------------------------------------


def test_update_all_and_with_filters(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    res = runner.invoke(cli, ["data", "update"])
    assert res.exit_code == 0
    assert "UPDATE REPORT" in res.output
    mock_data_service.update.assert_awaited_once_with(None, None, None)

    res_filtered = runner.invoke(
        cli,
        [
            "data",
            "update",
            "-p",
            "bybit",
            "-i",
            "bybit.perpetual.btcusdt",
            "-d",
            "bar_1h",
        ],
    )
    assert res_filtered.exit_code == 0
    mock_data_service.update.assert_awaited_with(
        Provider.BYBIT,
        make_iid("BYBIT.PERPETUAL.BTCUSDT"),
        MarketData.BAR_1H,
    )


@pytest.mark.parametrize(
    ("args", "expected_msg"),
    [
        (["-i", "bybit.perpetual.btcusdt"], "without '--provider'"),
        (["-p", "bybit", "-d", "bar_1h"], "without '--instrument'"),
    ],
)
def test_update_invalid_option_combinations(
    runner: CliRunner, args: list[str], expected_msg: str
) -> None:
    res = runner.invoke(cli, ["data", "update", *args])
    assert res.exit_code != 0
    assert expected_msg in res.output


# delete ---------------------------------------------------------------------


def test_delete_specific_and_all_with_confirm(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    res = runner.invoke(
        cli,
        [
            "data",
            "delete",
            "-p",
            "bybit",
            "-i",
            "bybit.perpetual.btcusdt",
            "-d",
            "bar_1h",
            "-y",
            "2025",
            "--yes",
        ],
    )
    assert res.exit_code == 0
    assert "DELETE REPORT" in res.output
    mock_data_service.delete.assert_called_once_with(
        Provider.BYBIT,
        make_iid("BYBIT.PERPETUAL.BTCUSDT"),
        MarketData.BAR_1H,
        Year(2025),
    )

    mock_data_service.delete.reset_mock()
    res_abort = runner.invoke(cli, ["data", "delete"], input="n\n")
    assert res_abort.exit_code != 0
    mock_data_service.delete.assert_not_called()

    res_all = runner.invoke(cli, ["data", "delete"], input="y\n")
    assert res_all.exit_code == 0
    mock_data_service.delete.assert_called_once_with(None, None, None, None)


@pytest.mark.parametrize(
    ("args", "expected_msg"),
    [
        (["-i", "bybit.perpetual.btcusdt"], "without '--provider'"),
        (["-p", "bybit", "-d", "bar_1h"], "without '--instrument'"),
        (
            ["-p", "bybit", "-i", "bybit.perpetual.btcusdt", "-y", "2025"],
            "without '--data'",
        ),
    ],
)
def test_delete_invalid_option_combinations(
    runner: CliRunner, args: list[str], expected_msg: str
) -> None:
    res = runner.invoke(cli, ["data", "delete", *args, "--yes"])
    assert res.exit_code != 0
    assert expected_msg in res.output


# sync & prune ---------------------------------------------------------------


def test_sync_flags_and_retry(
    runner: CliRunner,
    mock_data_service: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    res = runner.invoke(cli, ["data", "sync", "--force", "--status"])
    assert res.exit_code == 0
    assert "SYNC REPORT" in res.output
    mock_data_service.sync.assert_awaited_once_with(force=True, status=True)

    # Проверка ретрая при временной ошибке сети
    sleeps: list[float] = []
    monkeypatch.setattr(data_mod.time, "sleep", sleeps.append)

    sync_res = MagicMock()
    sync_res.report.return_value = "RECOVERED"
    mock_data_service.sync = AsyncMock(
        side_effect=[RuntimeError("temp glitch"), sync_res]
    )

    res_retry = runner.invoke(cli, ["data", "sync"])
    assert res_retry.exit_code == 0
    assert "RECOVERED" in res_retry.output
    assert len(sleeps) == 1


def test_prune(runner: CliRunner, mock_data_service: MagicMock) -> None:
    res = runner.invoke(cli, ["data", "prune"])
    assert res.exit_code == 0
    assert "PRUNE REPORT" in res.output
    mock_data_service.prune.assert_called_once_with()
