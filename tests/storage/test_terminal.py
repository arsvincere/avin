# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.storage.terminal import TerminalStorage


def test_terminal_storage_crud_and_names_sorting(tmp_path: Path) -> None:
    storage = TerminalStorage(tmp_path / "terminal")

    assert storage.names() == []
    assert not storage.is_exist("default")

    storage.save("scalp", b'{"name": "scalp"}')
    storage.save("default", b'{"name": "default"}')

    assert storage.is_exist("default")
    assert storage.names() == ["default", "scalp"]
    assert storage.load("default") == b'{"name": "default"}'

    # Deleting missing session is a safe no-op
    storage.delete("unknown")

    storage.delete("default")
    assert not storage.is_exist("default")
    assert storage.names() == ["scalp"]


def test_terminal_storage_errors(tmp_path: Path) -> None:
    storage = TerminalStorage(tmp_path)

    with pytest.raises(
        FileNotFoundError, match="Terminal session file not found"
    ):
        storage.load("missing")

    for bad_name in ("", "   ", "sub/name", "sub\\name"):
        with pytest.raises(ValueError):
            storage.is_exist(bad_name)
