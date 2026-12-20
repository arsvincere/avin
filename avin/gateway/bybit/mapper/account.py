# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from typing import Any

import msgspec

from avin.core.id import Id
from avin.domain.account.position import Position
from avin.domain.event.position import (
    PositionClosed,
    PositionEvent,
    PositionUpdated,
)
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.direction import Direction
from avin.domain.market.money import Money
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.venue import Venue
from avin.gateway.bybit.mapper.instrument import InstrumentMapper
from avin.gateway.bybit.mapper.schema import (
    BalanceMsg,
    PositionItem,
    PositionMsg,
)


class AccountMapper:
    @staticmethod
    def from_bybit_http_balances(
        raw_wallets: list[dict[str, Any]],
    ) -> list[Money]:
        # Bybit V5 возвращает список кошельков (для UNIFIED — один элемент),
        # внутри каждого лежит список монет coin: [...]
        wallets = msgspec.convert(raw_wallets, type=list[BalanceMsg])
        balances: list[Money] = []

        for wallet in wallets:
            for item in wallet.coin:
                # TODO: спотовые активы (монеты вне Currency) пока скипаются,
                # позже их нужно маппить в Position(Category.SPOT)
                currency = Currency.from_str(item.coin)
                if currency is None:
                    continue

                amount = Amount.from_str(item.walletBalance)
                if amount.is_zero:
                    continue

                balances.append(Money(amount, currency))

        return balances

    @staticmethod
    def from_bybit_ws_balances(
        raw_msg: dict[str, Any],
    ) -> list[Money]:
        # Bybit V5 WS wallet шлёт дельту только по изменившимся монетам
        # (включая нулевой остаток, когда баланс монеты обнулился)
        wallets = msgspec.convert(raw_msg["data"], type=list[BalanceMsg])
        balances: list[Money] = []

        for wallet in wallets:
            for item in wallet.coin:
                # TODO: спотовые активы (монеты вне Currency) пока скипаются,
                # позже их нужно маппить в Position(Category.SPOT)
                currency = Currency.from_str(item.coin)
                if currency is None:
                    continue

                amount = Amount.from_str(item.walletBalance)
                balances.append(Money(amount, currency))

        return balances

    @staticmethod
    def from_bybit_http_positions(
        account_id: Id,
        category: str,
        raw_positions: list[dict[str, Any]],
    ) -> list[Position]:
        items = msgspec.convert(raw_positions, type=list[PositionItem])
        cat = InstrumentMapper.from_bybit_category(category)
        positions: list[Position] = []

        for item in items:
            # Bybit шлет кучу пустых позиций, которые когда либо
            # были открыты а теперь закрыты
            qty = Quantity.from_str(item.size) if item.size else Quantity.ZERO
            if qty.is_zero or not item.side:
                continue

            positions.append(_to_domain_position(account_id, cat, item, qty))

        return positions

    @staticmethod
    def from_bybit_ws_positions(
        account_id: Id,
        raw_msg: dict[str, Any],
    ) -> list[PositionEvent]:
        msg = msgspec.convert(raw_msg, type=PositionMsg)

        return [_to_position_event(account_id, item) for item in msg.data]


def _to_domain_position(
    account_id: Id,
    cat: Category,
    item: PositionItem,
    qty: Quantity,
) -> Position:
    iid = InstrumentId(Exchange.BYBIT, cat, Ticker(item.symbol))
    direction = _to_direction(item.side)

    return Position(
        venue=Venue.BYBIT,
        account_id=account_id,
        iid=iid,
        dir=direction,
        qty=qty,
        avg_price=Price.from_str(item.avgPrice),
    )


def _to_position_event(
    account_id: Id,
    item: PositionItem,
) -> PositionEvent:
    cat = InstrumentMapper.from_bybit_category(item.category)
    iid = InstrumentId(Exchange.BYBIT, cat, Ticker(item.symbol))
    qty = Quantity.from_str(item.size) if item.size else Quantity.ZERO

    if qty.is_zero or not item.side:
        return PositionClosed(
            venue=Venue.BYBIT,
            account_id=account_id,
            iid=iid,
        )

    pos = Position(
        venue=Venue.BYBIT,
        account_id=account_id,
        iid=iid,
        dir=_to_direction(item.side),
        qty=qty,
        avg_price=Price.from_str(item.avgPrice),
    )

    return PositionUpdated(position=pos)


def _to_direction(side: str) -> Direction:
    if side == "Buy":
        return Direction.LONG

    if side == "Sell":
        return Direction.SHORT

    raise ValueError(f"Unknown Bybit position side: {side}")
