# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.time.timeframe import TimeFrame


@pytest.mark.parametrize(
    ("member", "expected_str", "expected_key"),
    [
        (MarketData.BAR_1M, "Bar 1M", "bar_1m"),
        (MarketData.BAR_5M, "Bar 5M", "bar_5m"),
        (MarketData.BAR_10M, "Bar 10M", "bar_10m"),
        (MarketData.BAR_15M, "Bar 15M", "bar_15m"),
        (MarketData.BAR_1H, "Bar 1H", "bar_1h"),
        (MarketData.BAR_4H, "Bar 4H", "bar_4h"),
        (MarketData.BAR_DAY, "Bar D", "bar_day"),
        (MarketData.BAR_WEEK, "Bar W", "bar_week"),
        (MarketData.BAR_MONTH, "Bar M", "bar_month"),
        (MarketData.TICK, "Tick", "tick"),
        (MarketData.BOOK, "Book", "book"),
        (MarketData.TRADE_STATS, "Trade Stats", "trade_stats"),
        (MarketData.ORDER_STATS, "Order Stats", "order_stats"),
        (MarketData.OB_STATS, "OB Stats", "ob_stats"),
    ],
)
def test_str_and_key(
    member: MarketData, expected_str: str, expected_key: str
) -> None:
    assert str(member) == expected_str
    assert member.key() == expected_key


def test_all_members_covered() -> None:
    assert len(MarketData) == 14


@pytest.mark.parametrize("member", list(MarketData))
def test_roundtrip_key(member: MarketData) -> None:
    assert MarketData.from_key(member.key()) is member


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("bar_1m", MarketData.BAR_1M),
        ("BAR_1H", MarketData.BAR_1H),
        ("  bar_day \n\t ", MarketData.BAR_DAY),
        ("tick", MarketData.TICK),
        ("TRADE_STATS", MarketData.TRADE_STATS),
        ("Ob_Stats", MarketData.OB_STATS),
    ],
)
def test_from_key_valid(raw: str, expected: MarketData) -> None:
    assert MarketData.from_key(raw) is expected


@pytest.mark.parametrize(
    "invalid_key", ["", "   ", "bar_2m", "1m", "candles", "unknown"]
)
def test_from_key_unknown_raises_value_error(invalid_key: str) -> None:
    with pytest.raises(
        ValueError, match=f"Unknown MarketData '{invalid_key}'"
    ):
        MarketData.from_key(invalid_key)


def test_from_key_error_lists_available_members() -> None:
    expected_list = ", ".join(m.name for m in MarketData)
    with pytest.raises(ValueError, match=f"Available: {expected_list}"):
        MarketData.from_key("invalid")


def test_is_bar_and_is_tick() -> None:
    assert MarketData.BAR_1M.is_bar is True
    assert MarketData.BAR_MONTH.is_bar is True
    assert MarketData.TICK.is_bar is False
    assert MarketData.BOOK.is_bar is False

    assert MarketData.TICK.is_tick is True
    assert MarketData.BAR_1M.is_tick is False
    assert MarketData.BOOK.is_tick is False


@pytest.mark.parametrize(
    ("md", "tf"),
    [
        (MarketData.BAR_1M, TimeFrame.M1),
        (MarketData.BAR_5M, TimeFrame.M5),
        (MarketData.BAR_10M, TimeFrame.M10),
        (MarketData.BAR_15M, TimeFrame.M15),
        (MarketData.BAR_1H, TimeFrame.H1),
        (MarketData.BAR_4H, TimeFrame.H4),
        (MarketData.BAR_DAY, TimeFrame.DAY),
        (MarketData.BAR_WEEK, TimeFrame.WEEK),
        (MarketData.BAR_MONTH, TimeFrame.MONTH),
    ],
)
def test_to_tf_and_from_tf_roundtrip(md: MarketData, tf: TimeFrame) -> None:
    assert md.to_tf() is tf
    assert MarketData.from_tf(tf) is md


def test_to_tf_non_bar_raises_value_error() -> None:
    with pytest.raises(ValueError, match="is not a bar market data type"):
        MarketData.TICK.to_tf()


@pytest.mark.parametrize(
    ("source", "target", "expected"),
    [
        (MarketData.BAR_1M, MarketData.BAR_1M, False),
        (MarketData.BAR_1M, MarketData.BAR_5M, True),
        (MarketData.BAR_1M, MarketData.BAR_10M, True),
        (MarketData.BAR_5M, MarketData.BAR_15M, True),
        (MarketData.BAR_10M, MarketData.BAR_15M, False),
        (MarketData.BAR_1H, MarketData.BAR_4H, True),
        (MarketData.BAR_4H, MarketData.BAR_1H, False),
        (MarketData.BAR_DAY, MarketData.BAR_MONTH, True),
        (MarketData.BAR_WEEK, MarketData.BAR_MONTH, False),
        (MarketData.BAR_MONTH, MarketData.BAR_DAY, False),
        (MarketData.TICK, MarketData.BAR_1M, False),
        (MarketData.BAR_1M, MarketData.TICK, False),
    ],
)
def test_can_convert(
    source: MarketData, target: MarketData, expected: bool
) -> None:
    assert MarketData.can_convert(source, target) is expected
