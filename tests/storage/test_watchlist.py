# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.storage.watchlist import WatchlistStorage


def test_watchlist_storage_crud_and_names_sorting(tmp_path: Path) -> None:
    storage = WatchlistStorage(tmp_path / "watchlist")

    assert storage.names() == []
    assert not storage.is_exist("crypto")

    storage.save("stocks", b'["MOEX.SHARE.SBER"]')
    storage.save("crypto", b'["BYBIT.PERPETUAL.BTCUSDT"]')

    assert storage.is_exist("crypto")
    assert storage.names() == ["crypto", "stocks"]
    assert storage.load("crypto") == b'["BYBIT.PERPETUAL.BTCUSDT"]'

    # Deleting missing watchlist is a safe no-op
    storage.delete("unknown")

    storage.delete("crypto")
    assert not storage.is_exist("crypto")
    assert storage.names() == ["stocks"]


def test_watchlist_storage_errors(tmp_path: Path) -> None:
    storage = WatchlistStorage(tmp_path)

    with pytest.raises(FileNotFoundError, match="Watchlist file not found"):
        storage.load("missing")

    for bad_name in ("", "   ", "sub/name", "sub\\name"):
        with pytest.raises(ValueError):
            storage.is_exist(bad_name)
