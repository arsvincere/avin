# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from unittest.mock import MagicMock

import avin.app.cli.main as main_mod
import avin.app.cli.terminal as terminal_mod
import pytest
from avin.app.cli.main import cli
from click.testing import CliRunner


def test_terminal_cli_launches_terminal_and_exits_with_code(
    tmp_workspace: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_ctx = MagicMock(wsp=tmp_workspace)
    monkeypatch.setattr(main_mod, "Context", lambda ws: fake_ctx)

    called_with: list[object] = []

    def _fake_run(ctx: object) -> int:
        called_with.append(ctx)
        return 0

    monkeypatch.setattr(terminal_mod, "run_terminal", _fake_run)

    runner = CliRunner()
    res = runner.invoke(cli, ["terminal"])
    assert res.exit_code == 0
    assert called_with == [fake_ctx]
