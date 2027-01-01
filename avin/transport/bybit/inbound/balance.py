# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

"""Bybit V5 WebSocket & REST wallet balance schema.

WS Topic: wallet
REST Endpoint: GET /v5/account/wallet-balance

Raw JSON example (WS):
{
    "id": "592324d2bce751-...",              # message id
    "topic": "wallet",                       # stream topic
    "creationTime": 1672364262474,           # packet creation time (ms)
    "data": [
        {
            "accountType": "UNIFIED",        # account type ("UNIFIED")
            "totalEquity": "1000.50",        # total account equity (USD)
            "totalWalletBalance": "1000.0",  # total wallet balance (USD)
            "totalAvailableBalance": "950",  # available balance (USD)
            "coin": [
                {
                    "coin": "USDT",          # currency code
                    "equity": "1000.50",     # coin equity
                    "walletBalance": "1000", # wallet balance (excl. uPnL)
                    "locked": "50.0",        # locked in active spot orders
                    "unrealisedPnl": "0.50"  # unrealised PnL for this coin
                }
            ]
        }
    ]
}
"""

import msgspec

from avin.core.id import Id
from avin.domain.event.port import BalanceUpdated
from avin.domain.market.currency import Currency
from avin.domain.market.money import Money
from avin.transport.bybit.inbound._mapper import InMapper


class BybitBalanceItem(msgspec.Struct, frozen=True):
    # Код валюты / монеты ("USDT", "BTC", "SOL"...)
    coin: str
    # Баланс кошелька без учета нереализованного PnL
    wallet_balance: str = msgspec.field(name="walletBalance")
    # Собственные средства по монете (walletBalance + unrealisedPnl)
    equity: str = ""
    # Сумма, замороженная в активных спотовых ордерах
    locked: str = ""
    # Нереализованный PnL по позициям в данной монете
    unrealised_pnl: str = msgspec.field(name="unrealisedPnl", default="")

    def to_money(self) -> Money | None:
        # TODO: спотовые активы (монеты вне Currency) пока скипаются,
        # позже их нужно маппить в Position(Category.SPOT)
        currency = Currency.from_str(self.coin)
        if currency is None:
            return None

        amount = InMapper.amount(self.wallet_balance)
        return Money(amount, currency)


class BybitWalletItem(msgspec.Struct, frozen=True):
    # Тип аккаунта ("UNIFIED")
    account_type: str = msgspec.field(name="accountType")
    # Список балансов по отдельным монетам
    coin: list[BybitBalanceItem]


class BybitWsBalanceMsg(msgspec.Struct, frozen=True):
    # Уникальный ID сообщения WebSocket
    id: str
    # Имя топика (всегда "wallet")
    topic: str
    # Время генерации пакета системой биржи (Unix timestamp, мс)
    creation_time: int = msgspec.field(name="creationTime")
    # Список обновлений по кошелькам (для UNIFIED всегда один элемент)
    data: list[BybitWalletItem]

    def to_balance_events(self, account_id: Id) -> list[BalanceUpdated]:
        # Bybit шлет дельту по изменившимся монетам, включая нулевой остаток
        events: list[BalanceUpdated] = []
        for wallet in self.data:
            for item in wallet.coin:
                money = item.to_money()
                if money is None:
                    continue

                events.append(BalanceUpdated(account_id, money))

        return events


class BybitHttpBalanceResponse(msgspec.Struct, frozen=True):
    # Список кошельков (для UNIFIED всегда один элемент)
    items: list[BybitWalletItem] = msgspec.field(name="list")

    def to_balances(self) -> list[Money]:
        balances: list[Money] = []
        for wallet in self.items:
            for item in wallet.coin:
                money = item.to_money()
                if money is None or money.is_zero:
                    continue

                balances.append(money)

        return balances
