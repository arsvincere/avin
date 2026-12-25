# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.data.converter import DataConverter
from avin.service.df import DfMapper
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from tests._factories.instrument import make_symbol
from tests._factories.market import make_bars


def test_data_converter_validation_empty_and_not_implemented(
    data_storage: DataStorage,
) -> None:
    converter = DataConverter(data_storage)
    symbol = make_symbol("BYBIT.PERPETUAL.BTCUSDT")

    # Недопустимая конвертация (5M -> 1M)
    with pytest.raises(ValueError, match="Cannot convert Bar 5M to Bar 1M"):
        converter.convert(
            Provider.BYBIT, symbol, MarketData.BAR_5M, MarketData.BAR_1M
        )

    # Если исходных файлов в storage нет — возвращает пустой результат
    empty_res = converter.convert(
        Provider.BYBIT, symbol, MarketData.BAR_1M, MarketData.BAR_5M
    )
    assert empty_res.is_empty is True

    empty_year_res = converter.convert(
        Provider.BYBIT,
        symbol,
        MarketData.BAR_1M,
        MarketData.BAR_5M,
        year=Year(2026),
    )
    assert empty_year_res.is_empty is True

    # Когда исходный файл есть, сейчас бросает NotImplementedError (заглушка)
    src_key = DataKey(Provider.BYBIT, symbol, MarketData.BAR_1M, Year(2026))
    data_storage.save_file(
        src_key,
        DfMapper.from_bars(
            make_bars(5, start="2026-01-01 00:00:00", tf=TimeFrame.M1)
        ),
    )

    with pytest.raises(
        NotImplementedError, match="Bar conversion is not implemented yet"
    ):
        converter.convert(
            Provider.BYBIT,
            symbol,
            MarketData.BAR_1M,
            MarketData.BAR_5M,
            year=Year(2026),
        )
