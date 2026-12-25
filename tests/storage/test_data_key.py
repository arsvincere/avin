# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.day import Day
from avin.domain.time.year import Year
from avin.storage.data_key import DataKey
from tests._factories.instrument import make_symbol

_SYMBOL = make_symbol("MOEX.SHARE.SBER")
_DAY = Day.from_key("2025-01-10")


@pytest.mark.parametrize(
    ("key", "expected_path", "is_file"),
    [
        (
            DataKey(),
            Path(""),
            False,
        ),
        (
            DataKey(Provider.TBANK),
            Path("tbank"),
            False,
        ),
        (
            DataKey(Provider.TBANK, _SYMBOL),
            Path("tbank/moex/share/sber"),
            False,
        ),
        (
            DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M),
            Path("tbank/moex/share/sber/bar_1m"),
            False,
        ),
        (
            DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M, Year(2025)),
            Path("tbank/moex/share/sber/bar_1m/2025.parquet"),
            True,
        ),
        (
            DataKey(Provider.TBANK, _SYMBOL, MarketData.TICK, Year(2025)),
            Path("tbank/moex/share/sber/tick/2025"),
            False,
        ),
        (
            DataKey(
                Provider.TBANK, _SYMBOL, MarketData.TICK, Year(2025), _DAY
            ),
            Path("tbank/moex/share/sber/tick/2025/2025-01-10.parquet"),
            True,
        ),
    ],
)
def test_market_data_key_path_and_flags(
    key: DataKey, expected_path: Path, is_file: bool
) -> None:
    assert key.path() == expected_path
    assert str(key) == str(expected_path)
    assert key.is_file is is_file
    assert key.is_dir is (not is_file)


@pytest.mark.parametrize(
    ("kwargs", "error_msg"),
    [
        (
            {"symbol": _SYMBOL},
            "without 'provider'",
        ),
        (
            {"provider": Provider.TBANK, "md": MarketData.BAR_1M},
            "without 'symbol'",
        ),
        (
            {
                "provider": Provider.TBANK,
                "symbol": _SYMBOL,
                "year": Year(2025),
            },
            "without 'md'",
        ),
        (
            {
                "provider": Provider.TBANK,
                "symbol": _SYMBOL,
                "md": MarketData.BAR_1M,
                "year": Year(2025),
                "day": _DAY,
            },
            "Cannot specify 'day' for market data",
        ),
        (
            {
                "provider": Provider.TBANK,
                "symbol": _SYMBOL,
                "md": MarketData.TICK,
                "day": _DAY,
            },
            "Cannot specify 'day' without 'year'",
        ),
        (
            {
                "provider": Provider.TBANK,
                "symbol": _SYMBOL,
                "md": MarketData.TICK,
                "year": Year(2024),
                "day": _DAY,
            },
            "does not match year",
        ),
    ],
)
def test_market_data_key_invalid_hierarchy(
    kwargs: dict[str, object], error_msg: str
) -> None:
    with pytest.raises(ValueError, match=error_msg):
        DataKey(**kwargs)  # type: ignore[arg-type]


def test_data_key_as_unpack_helpers() -> None:
    p_key = DataKey(Provider.TBANK)
    symbol_key = DataKey(Provider.TBANK, _SYMBOL)
    md_key = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M)
    file_key = DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M, Year(2025))
    day_key = DataKey(
        Provider.TBANK, _SYMBOL, MarketData.TICK, Year(2025), _DAY
    )

    assert symbol_key.as_provider_symbol() == (Provider.TBANK, _SYMBOL)
    assert md_key.as_provider_symbol_md() == (
        Provider.TBANK,
        _SYMBOL,
        MarketData.BAR_1M,
    )
    assert file_key.as_provider_symbol_md_year() == (
        Provider.TBANK,
        _SYMBOL,
        MarketData.BAR_1M,
        Year(2025),
    )
    assert day_key.as_provider_symbol_md_day() == (
        Provider.TBANK,
        _SYMBOL,
        MarketData.TICK,
        _DAY,
    )

    with pytest.raises(ValueError, match="Expected instrument DataKey"):
        p_key.as_provider_symbol()
    with pytest.raises(ValueError, match="Expected market data DataKey"):
        symbol_key.as_provider_symbol_md()
    with pytest.raises(ValueError, match="Expected year DataKey"):
        md_key.as_provider_symbol_md_year()
    with pytest.raises(ValueError, match="Expected day DataKey"):
        file_key.as_provider_symbol_md_day()


def test_data_key_from_path_and_errors() -> None:
    bar_rel = Path("tbank/moex/share/sber/bar_1m/2025.parquet")
    assert DataKey.from_path(bar_rel) == DataKey(
        Provider.TBANK, _SYMBOL, MarketData.BAR_1M, Year(2025)
    )

    tick_rel = Path("tbank/moex/share/sber/tick/2025/2025-01-10.parquet")
    assert DataKey.from_path(tick_rel) == DataKey(
        Provider.TBANK, _SYMBOL, MarketData.TICK, Year(2025), _DAY
    )

    with pytest.raises(ValueError, match="Expected relative path"):
        DataKey.from_path(Path("/tbank/moex/share/sber/bar_1m/2025.parquet"))

    with pytest.raises(ValueError, match="expected '.parquet' suffix"):
        DataKey.from_path(Path("tbank/moex/share/sber/bar_1m/2025.csv"))

    with pytest.raises(ValueError, match="Invalid tick key path"):
        DataKey.from_path(Path("tbank/moex/share/sber/tick/2025.parquet"))

    with pytest.raises(ValueError, match="Invalid bar key path"):
        DataKey.from_path(
            Path("tbank/moex/share/sber/bar_1m/2025/2025-01-10.parquet")
        )

    with pytest.raises(ValueError, match="Invalid market data key path"):
        DataKey.from_path(Path("tbank/moex/share/sber/2025.parquet"))


def test_data_key_level_properties() -> None:
    root_key = DataKey()
    p_key = DataKey(Provider.TBANK)
    symbol_key = DataKey(Provider.TBANK, _SYMBOL)
    md_key = DataKey(Provider.TBANK, _SYMBOL, MarketData.TICK)
    year_key = DataKey(Provider.TBANK, _SYMBOL, MarketData.TICK, Year(2025))
    day_key = DataKey(
        Provider.TBANK, _SYMBOL, MarketData.TICK, Year(2025), _DAY
    )

    assert root_key.is_root is True
    assert p_key.is_provider is True
    assert symbol_key.is_symbol is True
    assert md_key.is_md is True
    assert year_key.is_year is True
    assert day_key.is_day is True
    assert year_key.is_day is False


def test_data_key_add_operator_and_errors() -> None:
    root_key = DataKey()
    p_key = root_key + Provider.TBANK
    symbol_key = p_key + _SYMBOL
    bar_md_key = symbol_key + MarketData.BAR_1M
    year_key = bar_md_key + Year(2025)

    tick_md_key = symbol_key + MarketData.TICK
    tick_year_key = tick_md_key + Year(2025)
    tick_day_from_md = tick_md_key + _DAY
    tick_day_from_year = tick_year_key + _DAY

    assert symbol_key == DataKey(Provider.TBANK, _SYMBOL)
    assert bar_md_key == DataKey(Provider.TBANK, _SYMBOL, MarketData.BAR_1M)
    assert year_key == DataKey(
        Provider.TBANK, _SYMBOL, MarketData.BAR_1M, Year(2025)
    )
    assert tick_day_from_md == DataKey(
        Provider.TBANK, _SYMBOL, MarketData.TICK, Year(2025), _DAY
    )
    assert tick_day_from_year == tick_day_from_md

    with pytest.raises(ValueError, match="Cannot add Provider"):
        _ = p_key + Provider.TBANK

    with pytest.raises(ValueError, match="Cannot add InstrumentId"):
        _ = symbol_key + _SYMBOL

    with pytest.raises(ValueError, match="Cannot add MarketData"):
        _ = p_key + MarketData.BAR_1M

    with pytest.raises(ValueError, match="Cannot add Year"):
        _ = symbol_key + Year(2025)

    with pytest.raises(ValueError, match="Cannot add Day"):
        _ = symbol_key + _DAY

    with pytest.raises(TypeError):
        _ = p_key + "bad"  # type: ignore[operator]
