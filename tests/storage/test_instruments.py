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
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.storage.instruments import InstrumentsStorage
from avin.storage.instruments_key import InstrumentsKey


def test_save_load_and_is_exist(tmp_path: Path) -> None:
    storage = InstrumentsStorage(tmp_path)
    key = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL)
    raw = b'[{"ticker": "BTCUSDT"}]'

    assert not storage.is_exist(key)

    storage.save(key, raw)

    assert storage.is_exist(key)
    assert storage.is_exist(InstrumentsKey(Provider.BYBIT))
    assert storage.load(key) == raw


def test_save_and_load_validation_errors(tmp_path: Path) -> None:
    storage = InstrumentsStorage(tmp_path)
    dir_key = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT)
    file_key = InstrumentsKey(
        Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )

    with pytest.raises(ValueError, match="Expected file key"):
        storage.save(dir_key, b"data")

    with pytest.raises(ValueError, match="Cannot save empty data"):
        storage.save(file_key, b"")

    with pytest.raises(ValueError, match="Expected file key"):
        storage.load(dir_key)

    with pytest.raises(FileNotFoundError, match="Instruments file not found"):
        storage.load(file_key)


def test_keys_and_size(tmp_path: Path) -> None:
    storage = InstrumentsStorage(tmp_path)
    assert storage.keys() == []
    assert storage.keys(InstrumentsKey(Provider.BYBIT)) == []

    bybit_perp = InstrumentsKey(
        Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )
    bybit_spot = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.SPOT)
    tbank_share = InstrumentsKey(
        Provider.TBANK, Exchange.MOEX, Category.SHARE
    )

    storage.save(bybit_spot, b"spot_bytes")
    storage.save(bybit_perp, b"perp_bytes_longer")
    storage.save(tbank_share, b"share_bytes")

    assert storage.keys() == [bybit_perp, bybit_spot, tbank_share]
    assert storage.keys(InstrumentsKey(Provider.BYBIT)) == [
        bybit_perp,
        bybit_spot,
    ]
    assert storage.keys(InstrumentsKey(Provider.TBANK, Exchange.MOEX)) == [
        tbank_share
    ]

    with pytest.raises(ValueError, match="Expected directory key"):
        storage.keys(bybit_spot)

    assert storage.size(bybit_spot) == len(b"spot_bytes")
    assert storage.size(InstrumentsKey(Provider.BYBIT)) == len(
        b"spot_bytes"
    ) + len(b"perp_bytes_longer")

    with pytest.raises(FileNotFoundError, match="Instruments path not found"):
        storage.size(InstrumentsKey(Provider.MOEXALGO))


def test_delete_file_provider_and_root(tmp_path: Path) -> None:
    storage = InstrumentsStorage(tmp_path)
    spot_key = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.SPOT)
    perp_key = InstrumentsKey(
        Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )
    tbank_key = InstrumentsKey(Provider.TBANK, Exchange.MOEX, Category.SHARE)

    storage.save(spot_key, b"spot")
    storage.save(perp_key, b"perp")
    storage.save(tbank_key, b"share")

    # Безопасный no-op на несуществующем ключе
    storage.delete(
        InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.OPTION)
    )

    storage.delete(spot_key)
    assert not storage.is_exist(spot_key)
    assert storage.is_exist(perp_key)

    # Корневой InstrumentsKey() удаляет все провайдеры
    storage.delete(InstrumentsKey())
    assert list(tmp_path.iterdir()) == []
