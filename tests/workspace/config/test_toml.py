# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.domain.data.provider import Provider
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame
from avin.workspace.config.default import DefaultConfig
from avin.workspace.config.log import LogConfig
from avin.workspace.config.terminal import TerminalConfig
from avin.workspace.config.toml import ConfigToml
from tests._fixtures.workspace import DEFAULT_CONFIG_TOML


def test_load_valid_config(tmp_path: Path) -> None:
    cfg_file = tmp_path / "config.toml"
    cfg_file.write_text(DEFAULT_CONFIG_TOML, encoding="utf-8")

    cfg = ConfigToml(cfg_file)

    assert cfg.path == cfg_file.resolve()
    assert str(cfg) == str(cfg_file.resolve())

    assert cfg.log.level == "off"
    assert cfg.log.history == 7

    assert cfg.default.venue is Venue.BYBIT
    assert cfg.default.watchlist == "default"
    assert cfg.default.timeframe is TimeFrame.H1
    assert cfg.default.bars_count == 500
    assert cfg.default.tick_days == 5

    assert cfg.terminal.venue is Venue.BYBIT
    assert cfg.terminal.account == "Bybit Main"
    assert cfg.terminal.watchlist == "default"
    assert cfg.terminal.timeframe is TimeFrame.H1
    assert cfg.terminal.bars_count == 500
    assert cfg.terminal.tick_days == 5

    assert cfg.data.provider is Provider.BYBIT


@pytest.mark.parametrize(
    "level",
    [
        "off",
        "critical",
        "error",
        "warning",
        "info",
        "debug",
        "INFO",
        "  Warning  ",
    ],
)
def test_valid_log_levels_normalized(tmp_path: Path, level: str) -> None:
    content = DEFAULT_CONFIG_TOML.replace(
        'level = "off"', f'level = "{level}"'
    )
    cfg_file = tmp_path / "config.toml"
    cfg_file.write_text(content, encoding="utf-8")

    cfg = ConfigToml(cfg_file)
    assert cfg.log.level == level.strip().lower()


def test_zero_allowed_for_terminal_tick_days_and_log_history(
    tmp_path: Path,
) -> None:
    content = DEFAULT_CONFIG_TOML.replace("tick_days = 5", "tick_days = 0", 1)
    # В [default] вернём tick_days = 1, а в [terminal] оставим 0
    content = (
        content.replace("tick_days = 0", "tick_days = 1", 1)
        .replace("tick_days = 5", "tick_days = 0", 1)
        .replace("history = 7", "history = 0")
    )

    cfg_file = tmp_path / "config.toml"
    cfg_file.write_text(content, encoding="utf-8")

    cfg = ConfigToml(cfg_file)
    assert cfg.default.tick_days == 1
    assert cfg.terminal.tick_days == 0
    assert cfg.log.history == 0


def test_missing_file_raises_file_not_found(tmp_path: Path) -> None:
    missing = tmp_path / "config.toml"
    with pytest.raises(FileNotFoundError, match="Config file not found"):
        ConfigToml(missing)


def test_invalid_toml_syntax_raises_value_error(tmp_path: Path) -> None:
    cfg_file = tmp_path / "config.toml"
    cfg_file.write_text("[default\nbroken =", encoding="utf-8")

    with pytest.raises(ValueError, match="Error reading config.toml"):
        ConfigToml(cfg_file)


@pytest.mark.parametrize(
    "section_name", ["log", "default", "terminal", "data"]
)
def test_missing_section_raises_value_error(
    tmp_path: Path, section_name: str
) -> None:
    content = DEFAULT_CONFIG_TOML.replace(f"[{section_name}]", "[other]")
    cfg_file = tmp_path / "config.toml"
    cfg_file.write_text(content, encoding="utf-8")

    with pytest.raises(
        ValueError,
        match=f"Missing or invalid \\[{section_name}\\] section",
    ):
        ConfigToml(cfg_file)


@pytest.mark.parametrize(
    ("target_line", "replacement_line", "expected_key"),
    [
        ('level = "off"', 'level = "trace"', "log.level"),
        ("history = 7", "history = -5", "log.history"),
        ("history = 7", "history = true", "log.history"),
        ('venue = "bybit"', 'venue = "unknown"', "Unknown venue"),
        ('watchlist = "default"', 'watchlist = "   "', "default.watchlist"),
        ('timeframe = "1H"', 'timeframe = "99M"', "Unknown TimeFrame"),
        ("bars_count = 500", 'bars_count = "500"', "default.bars_count"),
        ("bars_count = 500", "bars_count = true", "default.bars_count"),
        ("bars_count = 500", "bars_count = 0", "default.bars_count"),
        ("tick_days = 5", "tick_days = 0", "default.tick_days"),
        ("tick_days = 5", "tick_days = false", "default.tick_days"),
        ('account = "Bybit Main"', 'account = ""', "terminal.account"),
        ('provider = "bybit"', 'provider = ""', "data.provider"),
        ('provider = "bybit"', "provider = 123", "data.provider"),
    ],
)
def test_invalid_field_values_raise_value_error(
    tmp_path: Path,
    target_line: str,
    replacement_line: str,
    expected_key: str,
) -> None:
    content = DEFAULT_CONFIG_TOML.replace(target_line, replacement_line, 1)
    cfg_file = tmp_path / "config.toml"
    cfg_file.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match=expected_key):
        ConfigToml(cfg_file)


def test_direct_struct_invariants() -> None:
    with pytest.raises(ValueError, match="Invalid 'log.level'"):
        LogConfig(level="trace", history=1)
    with pytest.raises(ValueError, match="Invalid 'log.history'"):
        LogConfig(level="info", history=-1)

    with pytest.raises(ValueError, match="Default watchlist cannot be empty"):
        DefaultConfig(Venue.BYBIT, "  ", TimeFrame.H1, 10, 1)
    with pytest.raises(ValueError, match="Invalid 'default.bars_count'"):
        DefaultConfig(Venue.BYBIT, "wl", TimeFrame.H1, 0, 1)
    with pytest.raises(ValueError, match="Invalid 'default.tick_days'"):
        DefaultConfig(Venue.BYBIT, "wl", TimeFrame.H1, 10, 0)

    with pytest.raises(ValueError, match="Terminal account cannot be empty"):
        TerminalConfig(Venue.BYBIT, "  ", "wl", TimeFrame.H1, 10, 0)
    with pytest.raises(
        ValueError, match="Terminal watchlist cannot be empty"
    ):
        TerminalConfig(Venue.BYBIT, "acc", "  ", TimeFrame.H1, 10, 0)
    with pytest.raises(ValueError, match="Invalid 'terminal.bars_count'"):
        TerminalConfig(Venue.BYBIT, "acc", "wl", TimeFrame.H1, 0, 0)
    with pytest.raises(ValueError, match="Invalid 'terminal.tick_days'"):
        TerminalConfig(Venue.BYBIT, "acc", "wl", TimeFrame.H1, 10, -1)
