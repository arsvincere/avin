# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.workspace.parser import Parser


def test_load_valid_and_invalid_toml(tmp_path: Path) -> None:
    valid_file = tmp_path / "sample.toml"
    valid_file.write_text('[sec]\nname = "ok"\ncount = 5\n', encoding="utf-8")

    data = Parser.load(valid_file)
    assert data == {"sec": {"name": "ok", "count": 5}}

    broken_file = tmp_path / "broken.toml"
    broken_file.write_text("[sec\nname = ", encoding="utf-8")

    with pytest.raises(ValueError, match="Error reading broken.toml"):
        Parser.load(broken_file)


def test_section_valid_and_errors() -> None:
    data: dict[str, object] = {"valid": {"a": 1}, "not_a_table": "str"}

    assert Parser.section(data, "valid", "cfg.toml") == {"a": 1}

    with pytest.raises(
        ValueError,
        match="Missing or invalid \\[missing\\] section in cfg.toml",
    ):
        Parser.section(data, "missing", "cfg.toml")

    with pytest.raises(
        ValueError,
        match="Missing or invalid \\[not_a_table\\] section in cfg.toml",
    ):
        Parser.section(data, "not_a_table", "cfg.toml")


def test_string_valid_and_errors() -> None:
    section: dict[str, object] = {
        "ok": "  hello  ",
        "empty": "   \t\n ",
        "num": 42,
    }

    assert Parser.string(section, "sec.ok", "cfg.toml") == "hello"

    for bad_key in ("missing", "empty", "num"):
        with pytest.raises(
            ValueError,
            match=f"Missing or invalid 'sec.{bad_key}' in cfg.toml",
        ):
            Parser.string(section, f"sec.{bad_key}", "cfg.toml")


def test_integer_valid_and_errors() -> None:
    section: dict[str, object] = {
        "zero": 0,
        "positive": 10,
        "negative": -1,
        "flag": True,
        "text": "10",
    }

    assert Parser.integer(section, "sec.zero", "cfg.toml", min_val=0) == 0
    assert (
        Parser.integer(section, "sec.positive", "cfg.toml", min_val=1) == 10
    )

    for bad_key in ("missing", "flag", "text"):
        with pytest.raises(
            ValueError,
            match=f"Missing or invalid integer 'sec.{bad_key}' in cfg.toml",
        ):
            Parser.integer(section, f"sec.{bad_key}", "cfg.toml", min_val=0)

    with pytest.raises(
        ValueError,
        match="Invalid 'sec.negative' in cfg.toml: expected >= 0, got -1",
    ):
        Parser.integer(section, "sec.negative", "cfg.toml", min_val=0)

    with pytest.raises(
        ValueError,
        match="Invalid 'sec.zero' in cfg.toml: expected >= 1, got 0",
    ):
        Parser.integer(section, "sec.zero", "cfg.toml", min_val=1)
