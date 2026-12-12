# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from avin.workspace.log import setup_logging
from avin.workspace.root import Workspace
from tests._fixtures.workspace import (
    DEFAULT_CONFIG_TOML,
    write_workspace_files,
)


def _create_workspace(root: Path, log_level: str = "debug") -> Workspace:
    config = DEFAULT_CONFIG_TOML.replace(
        'level = "off"', f'level = "{log_level}"'
    )
    write_workspace_files(root, config_toml=config)
    return Workspace.open()


@pytest.fixture(autouse=True)
def cleanup_logging() -> Iterator[None]:
    Workspace._reset()
    yield
    logger = logging.getLogger("avin")
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    logger.disabled = False
    Workspace._reset()


def test_console_and_file_output_formats(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    wsp = _create_workspace(tmp_path, log_level="debug")
    setup_logging(wsp)

    child_log = logging.getLogger("avin.domain.test_component")
    child_log.debug("Debug message")
    child_log.info("Info message")

    captured = capsys.readouterr()
    lines = captured.out.strip().splitlines()
    assert len(lines) == 2
    assert re.match(r"^\d{2}:\d{2}:\d{2} \[DEBUG\] Debug message$", lines[0])
    assert re.match(r"^\d{2}:\d{2}:\d{2} \[INFO\] Info message$", lines[1])

    log_file = wsp.dirs.log / "avin.log"
    assert log_file.is_file()
    file_lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(file_lines) == 2
    assert re.match(
        r"^test_log: \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} "
        r"\[DEBUG\] Debug message$",
        file_lines[0],
    )


def test_level_filtering(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    wsp = _create_workspace(tmp_path, log_level="warning")
    setup_logging(wsp)

    log = logging.getLogger("avin.core")
    log.debug("Hidden debug")
    log.info("Hidden info")
    log.warning("Visible warning")
    log.error("Visible error")

    captured = capsys.readouterr()
    assert "Hidden debug" not in captured.out
    assert "Hidden info" not in captured.out
    assert "[WARNING] Visible warning" in captured.out
    assert "[ERROR] Visible error" in captured.out


def test_off_level_disables_logging_and_creates_no_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    wsp = _create_workspace(tmp_path, log_level="off")
    logger = setup_logging(wsp)

    assert logger.disabled is True
    logging.getLogger("avin.core").critical("Should not appear")

    captured = capsys.readouterr()
    assert captured.out == ""
    assert not (wsp.dirs.log / "avin.log").exists()
