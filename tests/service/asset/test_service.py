# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
import pytest
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.time.day import Day
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.asset.service import AssetService
from avin.service.df import DfMapper
from avin.service.gateway.service import GatewayService
from avin.service.instruments.service import InstrumentsService
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.storage.instruments import InstrumentsStorage
from avin.storage.instruments_key import InstrumentsKey
from avin.workspace.root import Workspace
from tests._factories.instrument import (
    make_iid,
    make_perp_info,
    make_share_info,
    make_spot_info,
)
from tests._factories.market import make_bars, make_tick
from tests._factories.time import make_range


def test_asset_service_factories_and_data_loading(
    tmp_workspace: Workspace,
    data_storage: DataStorage,
    instruments_storage: InstrumentsStorage,
) -> None:
    perp_info = make_perp_info("BTCUSDT")
    spot_info = make_spot_info("BTCUSDT")
    share_info = make_share_info("SBER")

    instruments_storage.save(
        InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL),
        msgspec.json.encode([perp_info]),
    )
    instruments_storage.save(
        InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.SPOT),
        msgspec.json.encode([spot_info]),
    )
    instruments_storage.save(
        InstrumentsKey(Provider.TBANK, Exchange.MOEX, Category.SHARE),
        msgspec.json.encode([share_info]),
    )

    inst_svc = InstrumentsService(
        tmp_workspace,
        instruments_storage,
        GatewayService(tmp_workspace),
    )
    svc = AssetService(data_storage, inst_svc)

    perp = svc.asset(Provider.BYBIT, make_iid("BYBIT.PERPETUAL.BTCUSDT"))
    spot = svc.asset(Provider.BYBIT, make_iid("BYBIT.SPOT.BTCUSDT"))
    assert isinstance(perp, Perpetual)
    assert isinstance(spot, Spot)
    assert isinstance(
        svc.perp(Provider.BYBIT, make_iid("BYBIT.PERPETUAL.BTCUSDT")),
        Perpetual,
    )
    assert isinstance(
        svc.spot(Provider.BYBIT, make_iid("BYBIT.SPOT.BTCUSDT")),
        Spot,
    )

    with pytest.raises(ValueError, match="Unsupported asset category"):
        svc.asset(Provider.TBANK, make_iid("MOEX.SHARE.SBER"))

    # Ошибки при отсутствии исторических данных
    tr = make_range("2026-01-01 00:00:00", "2026-01-01 02:00:00")
    with pytest.raises(LookupError, match="No data found"):
        svc.load_df_last_rows(perp, MarketData.BAR_1H, 5)
    with pytest.raises(LookupError, match="No data found"):
        svc.load_df_last_days(perp, MarketData.BAR_1H, 1)
    with pytest.raises(LookupError, match="No data found"):
        svc.load_df_range(perp, MarketData.BAR_1H, tr)

    # Сохраняем бары и тики и проверяем все методы загрузки
    bars = make_bars(3, start="2026-01-01 00:00:00", tf=TimeFrame.H1)
    data_storage.save_file(
        DataKey(Provider.BYBIT, perp.iid, MarketData.BAR_1H, Year(2026)),
        DfMapper.from_bars(bars),
    )

    day = Day.from_key("2026-01-01")
    ticks = [
        make_tick("2026-01-01 00:30:00", price=100.0, qty=1.0),
        make_tick("2026-01-01 01:30:00", price=101.0, qty=2.0),
    ]
    data_storage.save_file(
        DataKey(Provider.BYBIT, perp.iid, MarketData.TICK, Year(2026), day),
        DfMapper.from_ticks(ticks),
    )

    assert svc.load_bars(perp, TimeFrame.H1, 2) == bars[1:]
    assert svc.load_bars_days(perp, TimeFrame.H1, 1) == bars
    assert svc.load_bars_range(perp, TimeFrame.H1, tr) == bars[:2]

    assert svc.load_ticks(perp, 1) == ticks[1:]
    assert svc.load_ticks_days(perp, 1) == ticks
    assert svc.load_ticks_range(perp, tr) == ticks
