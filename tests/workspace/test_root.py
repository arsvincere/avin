# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from avin.domain.data.provider import Provider
from avin.workspace.root import Workspace
from tests._fixtures.workspace import write_workspace_files

_SAMPLE_DATA = '[tbank]\ninstruments = ["MOEX.SHARE.SBER"]\n'
_SAMPLE_SECRET = 'tbank_token = "test_token"\n'


@pytest.fixture(autouse=True)
def reset_workspace() -> Iterator[None]:
    Workspace._reset()
    yield
    Workspace._reset()


def test_load_from_current_directory_and_singleton_behavior(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_workspace_files(
        tmp_path, data_toml=_SAMPLE_DATA, secret_toml=_SAMPLE_SECRET
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("AVIN_WORKSPACE", raising=False)

    ws1 = Workspace.open()
    ws2 = Workspace.open()

    assert ws1 is ws2
    assert str(ws1) == f"Workspace({tmp_path.resolve()})"
    assert ws1.dirs.root == tmp_path.resolve()
    assert ws1.cfg.data.provider is Provider.BYBIT
    assert ws1.data.providers == [Provider.TBANK]
    assert ws1.secret.tbank_token == "test_token"


def test_load_from_env_var_directory_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws_dir = tmp_path / "my_ws"
    write_workspace_files(ws_dir)

    empty_cwd = tmp_path / "other_cwd"
    empty_cwd.mkdir()
    monkeypatch.chdir(empty_cwd)
    monkeypatch.setenv("AVIN_WORKSPACE", str(ws_dir))

    ws = Workspace.open()
    assert ws.dirs.root == ws_dir.resolve()


def test_load_from_env_var_file_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws_dir = tmp_path / "my_ws"
    avin_file = write_workspace_files(ws_dir)

    empty_cwd = tmp_path / "other_cwd"
    empty_cwd.mkdir()
    monkeypatch.chdir(empty_cwd)
    monkeypatch.setenv("AVIN_WORKSPACE", str(avin_file))

    ws = Workspace.open()
    assert ws.dirs.path == avin_file.resolve()


def test_cwd_has_priority_over_env_var(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cwd_ws = tmp_path / "cwd_ws"
    env_ws = tmp_path / "env_ws"
    write_workspace_files(cwd_ws)
    write_workspace_files(env_ws)

    monkeypatch.chdir(cwd_ws)
    monkeypatch.setenv("AVIN_WORKSPACE", str(env_ws))

    ws = Workspace.open()
    assert ws.dirs.root == cwd_ws.resolve()


def test_not_found_anywhere_raises_file_not_found(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("AVIN_WORKSPACE", raising=False)

    with pytest.raises(FileNotFoundError, match="not found in current"):
        Workspace.open()


def test_invalid_env_var_path_raises_file_not_found(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("AVIN_WORKSPACE", str(tmp_path / "missing_ws"))

    with pytest.raises(FileNotFoundError, match="AVIN_WORKSPACE"):
        Workspace.open()


def test_direct_instantiation_raises_runtime_error() -> None:
    with pytest.raises(RuntimeError, match="Use Workspace.open\\(\\)"):
        Workspace(object())
