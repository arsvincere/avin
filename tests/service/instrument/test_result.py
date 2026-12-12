# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.service.instruments.result import (
    InstrumentCacheResult,
    InstrumentDeleteResult,
    InstrumentInfoResult,
    InstrumentPruneResult,
)
from avin.storage.instruments_key import InstrumentsKey
from tests._factories.data import make_instrument_pack
from tests._factories.instrument import make_perp_info, make_spot_info


def test_instrument_cache_result_and_validation() -> None:
    perp_pack = make_instrument_pack(
        [make_perp_info("BTCUSDT"), make_perp_info("ETHUSDT")],
        category=Category.PERPETUAL,
    )
    spot_pack = make_instrument_pack(
        [make_spot_info("BTCUSDT")],
        category=Category.SPOT,
    )

    res = InstrumentCacheResult(Provider.BYBIT, (perp_pack, spot_pack))
    assert res.total == 3
    report = res.report()
    assert "Bybit" in report
    assert "Perpetual" in report
    assert "Spot" in report
    assert "Total cached:" in report
    assert "3" in report

    with pytest.raises(ValueError, match="packs cannot be empty"):
        InstrumentCacheResult(Provider.BYBIT, ())

    with pytest.raises(ValueError, match="Pack provider mismatch"):
        InstrumentCacheResult(Provider.TBANK, (perp_pack,))


def test_instrument_info_result_and_validation() -> None:
    empty = InstrumentInfoResult(())
    assert empty.is_empty is True
    assert empty.total_count == 0
    assert empty.total_size == 0
    assert empty.report() == "No cached instruments found."

    k1 = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL)
    k2 = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.SPOT)
    res = InstrumentInfoResult(((k1, 100, 1024), (k2, 50, 2048)))

    assert res.is_empty is False
    assert res.total_count == 150
    assert res.total_size == 3072
    report = res.report()
    assert "Bybit" in report
    assert "150" in report

    dir_key = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT)
    with pytest.raises(ValueError, match="Expected file InstrumentsKey"):
        InstrumentInfoResult(((dir_key, 10, 100),))

    with pytest.raises(ValueError, match="'count' must be > 0"):
        InstrumentInfoResult(((k1, 0, 100),))

    with pytest.raises(ValueError, match="'size' must be >= 0"):
        InstrumentInfoResult(((k1, 10, -1),))


def test_instrument_prune_and_delete_results() -> None:
    empty_prune = InstrumentPruneResult(())
    assert empty_prune.is_empty is True
    assert empty_prune.report() == "Nothing to prune."

    prune = InstrumentPruneResult((Provider.TBANK, Provider.MOEXALGO))
    assert prune.is_empty is False
    assert (
        prune.report() == "Pruned cached instruments for: T-Bank, MOEXALGO."
    )

    key = InstrumentsKey(Provider.BYBIT)
    del_ok = InstrumentDeleteResult(key, deleted=True)
    assert del_ok.report() == "Deleted cached instruments: bybit"

    del_none = InstrumentDeleteResult(key, deleted=False)
    assert del_none.report() == "No cached instruments found: bybit"
