# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import pytest
from avin.domain.data.data_kind import DataKind
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import Symbol
from avin.storage.analytics_key import AnalyticsKey

_SYMBOL = Symbol.parse("BYBIT.PERPETUAL.BTCUSDT")


@pytest.mark.parametrize(
    ("key", "expected_path", "is_file"),
    [
        (
            AnalyticsKey(Provider.BYBIT),
            Path("bybit"),
            False,
        ),
        (
            AnalyticsKey(Provider.BYBIT, _SYMBOL),
            Path("bybit/bybit/perpetual/btcusdt"),
            False,
        ),
        (
            AnalyticsKey(Provider.BYBIT, _SYMBOL, MarketData.BAR_1H),
            Path("bybit/bybit/perpetual/btcusdt/bar_1h"),
            False,
        ),
        (
            AnalyticsKey(
                Provider.BYBIT, _SYMBOL, MarketData.BAR_1H, "bar.range"
            ),
            Path("bybit/bybit/perpetual/btcusdt/bar_1h/bar/range"),
            False,
        ),
        (
            AnalyticsKey(
                Provider.BYBIT,
                _SYMBOL,
                MarketData.BAR_1H,
                "bar.range.dist",
                DataKind.BIN,
            ),
            Path("bybit/bybit/perpetual/btcusdt/bar_1h/bar/range/dist.bin"),
            True,
        ),
    ],
)
def test_analytics_key_paths_and_flags(
    key: AnalyticsKey, expected_path: Path, is_file: bool
) -> None:
    assert key.path() == expected_path
    assert str(key) == str(expected_path)
    assert key.is_file is is_file
    assert key.is_dir is (not is_file)


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        (
            {"provider": Provider.BYBIT, "md": MarketData.BAR_1H},
            "without 'symbol'",
        ),
        (
            {"provider": Provider.BYBIT, "symbol": _SYMBOL, "name": "bar.summary"},
            "without 'md'",
        ),
        (
            {
                "provider": Provider.BYBIT,
                "symbol": _SYMBOL,
                "md": MarketData.BAR_1H,
                "kind": DataKind.JSON,
            },
            "without 'name'",
        ),
        (
            {
                "provider": Provider.BYBIT,
                "symbol": _SYMBOL,
                "md": MarketData.BAR_1H,
                "name": "",
            },
            "cannot be empty",
        ),
        (
            {
                "provider": Provider.BYBIT,
                "symbol": _SYMBOL,
                "md": MarketData.BAR_1H,
                "name": "bar..summary",
            },
            "must be dot-separated",
        ),
        (
            {
                "provider": Provider.BYBIT,
                "symbol": _SYMBOL,
                "md": MarketData.BAR_1H,
                "name": "bar/summary",
            },
            "must be dot-separated",
        ),
        (
            {
                "provider": Provider.BYBIT,
                "symbol": _SYMBOL,
                "md": MarketData.BAR_1H,
                "name": "bar\\summary",
            },
            "must be dot-separated",
        ),
    ],
)
def test_analytics_key_invalid_args_raise_value_error(
    kwargs: dict[str, object], match: str
) -> None:
    with pytest.raises(ValueError, match=match):
        AnalyticsKey(**kwargs)  # type: ignore[arg-type]
