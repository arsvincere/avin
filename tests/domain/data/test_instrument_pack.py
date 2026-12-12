# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from tests._factories.instrument import (
    make_perp_info,
    make_share_info,
    make_spot_info,
)


def test_new_valid_pack() -> None:
    inst1 = make_share_info("SBER")
    inst2 = make_share_info("GAZP")

    pack = InstrumentPack(
        provider=Provider.TBANK,
        exchange=Exchange.MOEX,
        category=Category.SHARE,
        instruments=[inst1, inst2],
    )

    assert pack.provider is Provider.TBANK
    assert pack.exchange is Exchange.MOEX
    assert pack.category is Category.SHARE
    assert len(pack) == 2
    assert list(pack) == [inst1, inst2]
    assert pack.instruments == [inst1, inst2]
    assert str(pack) == "InstrumentPack[tbank-moex-share, count=2]"


def test_instruments_returns_defensive_copy() -> None:
    inst = make_share_info()
    pack = InstrumentPack(
        Provider.TBANK, Exchange.MOEX, Category.SHARE, [inst]
    )

    copied = pack.instruments
    copied.clear()

    assert len(pack) == 1


def test_add_valid_instrument() -> None:
    inst1 = make_share_info("SBER")
    inst2 = make_share_info("GAZP")
    inst3 = make_share_info("LKOH")

    pack = InstrumentPack(
        Provider.TBANK, Exchange.MOEX, Category.SHARE, [inst1, inst2]
    )
    pack.add(inst3)

    assert len(pack) == 3
    assert pack.instruments == [inst1, inst2, inst3]


def test_new_empty_raises_value_error() -> None:
    with pytest.raises(
        ValueError,
        match="InstrumentPack \\[T-Bank MOEX Share\\] cannot be empty",
    ):
        InstrumentPack(Provider.TBANK, Exchange.MOEX, Category.SHARE, [])


def test_provider_mismatch_raises_value_error() -> None:
    wrong = make_perp_info("BTCUSDT")

    with pytest.raises(ValueError, match="Instrument provider mismatch"):
        InstrumentPack(
            Provider.TBANK, Exchange.BYBIT, Category.PERPETUAL, [wrong]
        )


def test_exchange_mismatch_raises_value_error() -> None:
    wrong = make_perp_info("BTCUSDT")

    with pytest.raises(ValueError, match="Instrument exchange mismatch"):
        InstrumentPack(
            Provider.BYBIT, Exchange.MOEX, Category.PERPETUAL, [wrong]
        )


def test_category_mismatch_raises_value_error() -> None:
    wrong = make_spot_info("BTCUSDT")

    with pytest.raises(ValueError, match="Instrument category mismatch"):
        InstrumentPack(
            Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL, [wrong]
        )


def test_duplicate_instrument_raises_value_error() -> None:
    sber = make_share_info("SBER")
    pack = InstrumentPack(
        Provider.TBANK, Exchange.MOEX, Category.SHARE, [sber]
    )

    with pytest.raises(ValueError, match="Duplicate instrument id in pack"):
        pack.add(sber)

    assert len(pack) == 1


def test_from_instruments_groups_by_exchange_and_category() -> None:
    assert InstrumentPack.from_instruments(Provider.BYBIT, []) == []

    perp_btc = make_perp_info("BTCUSDT")
    perp_eth = make_perp_info("ETHUSDT")
    spot_btc = make_spot_info("BTCUSDT")

    packs = InstrumentPack.from_instruments(
        Provider.BYBIT, [perp_btc, spot_btc, perp_eth]
    )

    assert len(packs) == 2
    assert packs[0].category is Category.PERPETUAL
    assert packs[0].instruments == [perp_btc, perp_eth]
    assert packs[1].category is Category.SPOT
    assert packs[1].instruments == [spot_btc]
