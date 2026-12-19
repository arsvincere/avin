# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.year import Year
from avin.workspace.data.toml import DataToml, ProviderConfig

_BTC = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
_ETH = InstrumentId.parse("BYBIT.PERPETUAL.ETHUSDT")


def _write_toml(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "data.toml"
    path.write_text(body, encoding="utf-8")
    return path


# ProviderConfig -------------------------------------------------------------


def test_provider_config_methods_and_is_allowed() -> None:
    cfg = ProviderConfig(
        provider=Provider.BYBIT,
        instruments=[_BTC],
        bars_first_year=Year(2024),
        ticks_first_year=Year(2025),
        download=[MarketData.BAR_1M, MarketData.TICK],
        convert=[(MarketData.BAR_1M, MarketData.BAR_5M)],
    )

    assert cfg.first_year(MarketData.BAR_1M) == Year(2024)
    assert cfg.first_year(MarketData.TICK) == Year(2025)
    assert cfg.first_year(MarketData.BOOK) is None

    assert cfg.is_allowed(_BTC, MarketData.BAR_1M, Year(2024)) is True
    assert cfg.is_allowed(_BTC, MarketData.BAR_1M, Year(2023)) is False
    assert cfg.is_allowed(_BTC, MarketData.TICK, Year(2025)) is True
    assert cfg.is_allowed(_BTC, MarketData.TICK, Year(2024)) is False
    assert cfg.is_allowed(_BTC, MarketData.BAR_5M, Year(2024)) is True
    assert cfg.is_allowed(_BTC, MarketData.BAR_5M, Year(2023)) is False
    assert cfg.is_allowed(_BTC, MarketData.BAR_1H, Year(2025)) is False
    assert cfg.is_allowed(_ETH, MarketData.BAR_1M, Year(2025)) is False


def test_provider_config_validation_errors() -> None:
    with pytest.raises(ValueError, match="Cannot convert"):
        ProviderConfig(
            Provider.BYBIT,
            [_BTC],
            Year(2024),
            None,
            [MarketData.BAR_5M],
            [(MarketData.BAR_5M, MarketData.BAR_1M)],
        )

    with pytest.raises(ValueError, match="bars_first_year"):
        ProviderConfig(
            Provider.BYBIT, [_BTC], None, None, [MarketData.BAR_1M], []
        )

    with pytest.raises(ValueError, match="ticks_first_year"):
        ProviderConfig(
            Provider.BYBIT, [_BTC], None, None, [MarketData.TICK], []
        )

    with pytest.raises(ValueError, match="is not listed"):
        ProviderConfig(
            Provider.BYBIT,
            [_BTC],
            Year(2024),
            None,
            [MarketData.BAR_1H],
            [(MarketData.BAR_1M, MarketData.BAR_5M)],
        )

    with pytest.raises(ValueError, match="Duplicate conversion target"):
        ProviderConfig(
            Provider.BYBIT,
            [_BTC],
            Year(2024),
            None,
            [MarketData.BAR_1M],
            [
                (MarketData.BAR_1M, MarketData.BAR_5M),
                (MarketData.BAR_1M, MarketData.BAR_5M),
            ],
        )


# DataToml -------------------------------------------------------------------


def test_data_toml_parse_and_queries(tmp_path: Path) -> None:
    path = _write_toml(
        tmp_path,
        """
[bybit]
instruments = ["BYBIT.PERPETUAL.BTCUSDT"]

[bybit.download]
bars_first_year = 2024
ticks_first_year = 2025
data = ["bar_1m", "tick"]

[bybit.convert]
bar_1m = "bar_5m"

[tbank]
instruments = ["MOEX.SHARE.SBER"]
""",
    )

    manifest = DataToml(path)
    assert manifest.path == path.resolve()
    assert str(manifest) == str(path.resolve())
    assert manifest.providers == [Provider.BYBIT, Provider.TBANK]
    assert len(manifest.configs) == 2

    bybit_cfg = manifest.get_config(Provider.BYBIT)
    assert bybit_cfg is not None
    assert bybit_cfg.convert == [(MarketData.BAR_1M, MarketData.BAR_5M)]
    assert manifest.get_config(Provider.MOEXALGO) is None

    assert (
        manifest.is_allowed(
            Provider.BYBIT, _BTC, MarketData.BAR_5M, Year(2024)
        )
        is True
    )
    assert (
        manifest.is_allowed(
            Provider.MOEXALGO, _BTC, MarketData.BAR_1M, Year(2024)
        )
        is False
    )


def test_data_toml_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        DataToml(tmp_path / "missing.toml")


@pytest.mark.parametrize(
    ("toml_body", "match"),
    [
        ("bybit = 123\n", "must be a table"),
        ("[bybit]\n", "instruments"),
        ("[bybit]\ninstruments = []\ndownload = 123\n", "must be a table"),
        (
            "[bybit]\ninstruments = []\n[bybit.download]\n"
            'bars_first_year = "2024"\n',
            "expected int",
        ),
        (
            '[bybit]\ninstruments = []\n[bybit.download]\ndata = "bar_1m"\n',
            "expected list of strings",
        ),
        ("[bybit]\ninstruments = []\nconvert = 123\n", "must be a table"),
        (
            "[bybit]\ninstruments = []\n[bybit.convert]\n"
            'bar_1m = ["bar_5m"]\n',
            "expected string",
        ),
    ],
)
def test_data_toml_parse_errors(
    tmp_path: Path, toml_body: str, match: str
) -> None:
    path = _write_toml(tmp_path, toml_body)
    with pytest.raises(ValueError, match=match):
        DataToml(path)
