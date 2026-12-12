# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from avin.workspace.avin.toml import AvinToml
from tests._fixtures.workspace import DEFAULT_AVIN_TOML


def test_load_relative_paths(tmp_path: Path) -> None:
    toml_file = tmp_path / "AVIN.toml"
    toml_file.write_text(DEFAULT_AVIN_TOML, encoding="utf-8")

    cfg = AvinToml(toml_file)

    assert cfg.path == toml_file.resolve()
    assert cfg.root == tmp_path.resolve()
    assert str(cfg) == str(toml_file.resolve())

    assert cfg.cfg == (tmp_path / "cfg").resolve()
    assert cfg.log == (tmp_path / "log").resolve()
    assert cfg.market_data == (tmp_path / "market_data").resolve()
    assert cfg.instruments == (tmp_path / "instruments").resolve()
    assert cfg.watchlist == (tmp_path / "watchlist").resolve()
    assert cfg.analytics == (tmp_path / "analytics").resolve()
    assert cfg.search == (tmp_path / "search").resolve()
    assert cfg.terminal == (tmp_path / "terminal").resolve()
    assert cfg.test == (tmp_path / "test").resolve()


def test_load_mixed_relative_and_absolute_paths(tmp_path: Path) -> None:
    external_cfg = (tmp_path / "home_config" / "avin").resolve()
    external_data = (tmp_path / "external_hdd" / "market_data").resolve()

    content = DEFAULT_AVIN_TOML.replace(
        'cfg = "cfg"', f'cfg = "{external_cfg.as_posix()}"'
    ).replace(
        'market_data = "market_data"',
        f'market_data = "{external_data.as_posix()}"',
    )
    toml_file = tmp_path / "AVIN.toml"
    toml_file.write_text(content, encoding="utf-8")

    cfg = AvinToml(toml_file)

    assert cfg.cfg == external_cfg
    assert cfg.market_data == external_data
    assert cfg.log == (tmp_path / "log").resolve()


def test_missing_file_raises_file_not_found(tmp_path: Path) -> None:
    missing = tmp_path / "AVIN.toml"
    with pytest.raises(FileNotFoundError, match="Workspace file not found"):
        AvinToml(missing)


def test_directory_instead_of_file_raises_file_not_found(
    tmp_path: Path,
) -> None:
    with pytest.raises(FileNotFoundError, match="Workspace file not found"):
        AvinToml(tmp_path)


def test_invalid_toml_syntax_raises_decode_error(tmp_path: Path) -> None:
    toml_file = tmp_path / "AVIN.toml"
    toml_file.write_text("[dirs\nbroken = ", encoding="utf-8")

    with pytest.raises(tomllib.TOMLDecodeError):
        AvinToml(toml_file)


def test_missing_dirs_section_raises_value_error(tmp_path: Path) -> None:
    toml_file = tmp_path / "AVIN.toml"
    toml_file.write_text('title = "AVIN"\n', encoding="utf-8")

    with pytest.raises(
        ValueError, match="Missing or invalid \\[dirs\\] section"
    ):
        AvinToml(toml_file)


@pytest.mark.parametrize(
    "missing_key",
    [
        "cfg",
        "log",
        "market_data",
        "instruments",
        "watchlist",
        "analytics",
        "search",
        "terminal",
        "test",
    ],
)
def test_missing_required_dir_raises_value_error(
    tmp_path: Path, missing_key: str
) -> None:
    lines = [
        line
        for line in DEFAULT_AVIN_TOML.strip().splitlines()
        if not line.startswith(f"{missing_key} =")
    ]
    toml_file = tmp_path / "AVIN.toml"
    toml_file.write_text("\n".join(lines), encoding="utf-8")

    with pytest.raises(
        ValueError,
        match=f"Missing or invalid path for 'dirs.{missing_key}'",
    ):
        AvinToml(toml_file)


@pytest.mark.parametrize("bad_value", ['""', '"   "', "123", "true"])
def test_empty_or_non_str_dir_value_raises_value_error(
    tmp_path: Path, bad_value: str
) -> None:
    content = DEFAULT_AVIN_TOML.replace('cfg = "cfg"', f"cfg = {bad_value}")
    toml_file = tmp_path / "AVIN.toml"
    toml_file.write_text(content, encoding="utf-8")

    with pytest.raises(
        ValueError, match="Missing or invalid path for 'dirs.cfg'"
    ):
        AvinToml(toml_file)


@pytest.mark.parametrize(
    "unexpanded_path",
    [
        "~/.config/avin",
        "$HOME/avin",
        "${HOME}/avin",
        "data/$USER",
    ],
)
def test_path_expansion_syntax_raises_value_error(
    tmp_path: Path, unexpanded_path: str
) -> None:
    content = DEFAULT_AVIN_TOML.replace(
        'cfg = "cfg"', f'cfg = "{unexpanded_path}"'
    )
    toml_file = tmp_path / "AVIN.toml"
    toml_file.write_text(content, encoding="utf-8")

    with pytest.raises(
        ValueError, match="Path expansion is not supported for 'dirs.cfg'"
    ):
        AvinToml(toml_file)
