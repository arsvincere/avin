# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.event.position import PositionClosed, PositionUpdated
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.direction import Direction
from avin.domain.market.money import Money
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.gateway.bybit.bak.mapper.account import AccountMapper
from tests._factories.instrument import make_symbol


def test_from_bybit_balances_filters_unknown_coins() -> None:
    raw = [
        {
            "accountType": "UNIFIED",
            "coin": [
                {
                    "coin": "USDT",
                    "walletBalance": "1250.5",
                    "equity": "1260.0",
                    "locked": "0",
                    "unrealisedPnl": "9.5",
                },
                {
                    "coin": "UNKNOWN_COIN",
                    "walletBalance": "999",
                    "equity": "999",
                    "locked": "0",
                    "unrealisedPnl": "0",
                },
                {
                    "coin": "BTC",
                    "walletBalance": "0.25",
                    "equity": "0.25",
                    "locked": "0",
                    "unrealisedPnl": "0",
                },
            ],
        }
    ]

    balances = AccountMapper.from_bybit_http_balances(raw)
    assert balances == [
        Money(Amount(1250.5), Currency.USDT),
        Money(Amount(0.25), Currency.BTC),
    ]


def test_from_bybit_positions_skips_empty_and_maps_directions() -> None:
    raw = [
        {
            "symbol": "BTCUSDT",
            "side": "Buy",
            "size": "1.5",
            "avgPrice": "50000",
        },
        {
            "symbol": "ETHUSDT",
            "side": "Sell",
            "size": "2.0",
            "avgPrice": "3000",
        },
        {"symbol": "SOLUSDT", "side": "", "size": "0", "avgPrice": "0"},
    ]

    positions = AccountMapper.from_bybit_http_positions("linear", raw)
    assert len(positions) == 2

    assert positions[0].symbol == make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    assert positions[0].dir is Direction.LONG
    assert positions[0].qty == Quantity(1.5)
    assert positions[0].avg_price == Price(50000.0)

    assert positions[1].symbol == make_symbol("BYBIT.PERPETUAL.ETHUSDT")
    assert positions[1].dir is Direction.SHORT

    with pytest.raises(ValueError, match="Unknown Bybit position side"):
        AccountMapper.from_bybit_http_positions(
            "linear",
            [
                {
                    "symbol": "BTCUSDT",
                    "side": "Both",
                    "size": "1",
                    "avgPrice": "1",
                }
            ],
        )


def test_from_bybit_ws_positions() -> None:
    raw_msg = {
        "topic": "position",
        "data": [
            {
                "category": "linear",
                "symbol": "BTCUSDT",
                "side": "Buy",
                "size": "0.5",
                "avgPrice": "51000",
            },
            {
                "category": "linear",
                "symbol": "ETHUSDT",
                "side": "",
                "size": "0",
                "avgPrice": "0",
            },
        ],
    }

    events = AccountMapper.from_bybit_ws_positions(raw_msg)
    assert len(events) == 2

    assert isinstance(events[0], PositionUpdated)
    assert events[0].position.symbol == make_symbol("BYBIT.PERPETUAL.BTCUSDT")
    assert events[0].position.qty == Quantity(0.5)

    assert events[1] == PositionClosed(
        symbol=make_symbol("BYBIT.PERPETUAL.ETHUSDT")
    )
