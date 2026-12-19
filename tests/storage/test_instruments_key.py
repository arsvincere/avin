# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import pytest
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.storage.instruments_key import InstrumentsKey


@pytest.mark.parametrize(
    ("key", "expected_path", "is_file", "is_dir"),
    [
        (
            InstrumentsKey(Provider.BYBIT),
            Path("bybit"),
            False,
            True,
        ),
        (
            InstrumentsKey(Provider.BYBIT, Exchange.BYBIT),
            Path("bybit/bybit"),
            False,
            True,
        ),
        (
            InstrumentsKey(
                Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
            ),
            Path("bybit/bybit/perpetual.json"),
            True,
            False,
        ),
    ],
)
def test_instrument_key_path_and_flags(
    key: InstrumentsKey, expected_path: Path, is_file: bool, is_dir: bool
) -> None:
    assert key.path() == expected_path
    assert str(key) == str(expected_path)
    assert key.is_file is is_file
    assert key.is_dir is is_dir


def test_instrument_key_category_without_exchange() -> None:
    with pytest.raises(ValueError, match="without 'exchange'"):
        InstrumentsKey(Provider.BYBIT, category=Category.SPOT)


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (
            Path("bybit/bybit/perpetual.json"),
            InstrumentsKey(
                Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
            ),
        ),
        (
            Path("tbank/moex/share.json"),
            InstrumentsKey(Provider.TBANK, Exchange.MOEX, Category.SHARE),
        ),
    ],
)
def test_instrument_key_from_path_valid(
    path: Path, expected: InstrumentsKey
) -> None:
    assert InstrumentsKey.from_path(path) == expected


def test_instrument_key_from_path_absolute_raises() -> None:
    with pytest.raises(ValueError, match="Expected relative path"):
        InstrumentsKey.from_path(Path("/bybit/bybit/spot.json"))


@pytest.mark.parametrize(
    "bad_path",
    [
        Path("bybit"),
        Path("bybit/bybit"),
        Path("bybit/bybit/spot/extra.json"),
        Path("bybit/bybit/spot.txt"),
        Path("bybit/bybit/spot"),
    ],
)
def test_instrument_key_from_path_invalid_structure(bad_path: Path) -> None:
    with pytest.raises(ValueError, match="Invalid instrument key path"):
        InstrumentsKey.from_path(bad_path)


@pytest.mark.parametrize(
    "unknown_path",
    [
        Path("unknown/bybit/spot.json"),
        Path("bybit/unknown/spot.json"),
        Path("bybit/bybit/unknown.json"),
    ],
)
def test_instrument_key_from_path_unknown_domain_key(
    unknown_path: Path,
) -> None:
    with pytest.raises(ValueError):
        InstrumentsKey.from_path(unknown_path)


def test_instrument_key_as_unpack_helpers() -> None:
    p_key = InstrumentsKey(Provider.BYBIT)
    ex_key = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT)
    cat_key = InstrumentsKey(
        Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )

    assert ex_key.as_provider_exchange() == (Provider.BYBIT, Exchange.BYBIT)
    assert cat_key.as_provider_exchange_category() == (
        Provider.BYBIT,
        Exchange.BYBIT,
        Category.PERPETUAL,
    )

    with pytest.raises(ValueError, match="Expected exchange InstrumentsKey"):
        p_key.as_provider_exchange()
    with pytest.raises(ValueError, match="Expected category InstrumentsKey"):
        ex_key.as_provider_exchange_category()
