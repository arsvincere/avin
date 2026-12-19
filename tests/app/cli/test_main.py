# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import avin.app.cli.main as main_mod
import click
import pytest
from click.testing import CliRunner


def test_cli_initializes_workspace_and_logging(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[object] = []
    fake_ws = object()
    fake_ctx = object()

    monkeypatch.setattr(main_mod.Workspace, "open", lambda: fake_ws)
    monkeypatch.setattr(main_mod, "setup_logging", calls.append)
    monkeypatch.setattr(main_mod, "Context", lambda ws: fake_ctx)

    @main_mod.cli.command("dummy-ws")
    @click.pass_obj
    def _dummy_ws(obj: object) -> None:
        assert obj is fake_ctx
        click.echo("ok")

    try:
        runner = CliRunner()
        res = runner.invoke(main_mod.cli, ["dummy-ws"])
    finally:
        main_mod.cli.commands.pop("dummy-ws", None)

    assert res.exit_code == 0
    assert res.output == "ok\n"
    assert calls == [fake_ws]


@pytest.mark.parametrize("cmd_name", ["init", "new"])
def test_cli_skips_workspace_for_init_and_new(
    monkeypatch: pytest.MonkeyPatch, cmd_name: str
) -> None:
    def _fail_ws() -> None:
        raise AssertionError("Workspace.open() should not be called")

    monkeypatch.setattr(main_mod.Workspace, "open", _fail_ws)

    @main_mod.cli.command(cmd_name)
    def _dummy_no_ws() -> None:
        click.echo(f"ran {cmd_name}")

    try:
        runner = CliRunner()
        res = runner.invoke(main_mod.cli, [cmd_name])
    finally:
        main_mod.cli.commands.pop(cmd_name, None)

    assert res.exit_code == 0
    assert res.output == f"ran {cmd_name}\n"


def test_main_catches_exception_and_exits_with_code_1(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def _boom() -> None:
        raise RuntimeError("something went wrong")

    monkeypatch.setattr(main_mod, "cli", _boom)

    with pytest.raises(SystemExit) as exc_info:
        main_mod.main()

    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert "Error: something went wrong" in captured.err
