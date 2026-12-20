# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import msgspec


class BarItem(msgspec.Struct, frozen=True):
    start: int  # время открытия свечи (мс)
    end: int  # время закрытия свечи (мс)
    interval: str  # таймфрейм ("1", "5", "60", "D", "W", "M")
    open: str  # цена открытия
    close: str  # текущая или итоговая цена закрытия
    high: str  # максимальная цена за интервал
    low: str  # минимальная цена за интервал
    volume: str  # объём торгов в базовой валюте
    turnover: str  # оборот в валюте котирования (например USDT)
    confirm: bool  # True — свеча закрыта, False — ещё формируется
    timestamp: int  # время генерации снимка свечи движком (мс)


class BarMsg(msgspec.Struct, frozen=True):
    topic: str  # имя топика (например "kline.1.BTCUSDT")
    type: str  # тип пакета ("snapshot")
    ts: int  # время отправки пакета сервером (мс)
    data: list[BarItem]  # список обновлений свечей


class TickItem(msgspec.Struct, frozen=True):
    time: int = msgspec.field(name="T")  # время сделки (мс)
    symbol: str = msgspec.field(name="s")  # тикер инструмента ("BTCUSDT")
    side: str = msgspec.field(name="S")  # направление ("Buy" / "Sell")
    qty: str = msgspec.field(name="v")  # объём в базовой валюте
    price: str = msgspec.field(name="p")  # цена сделки


class TickMsg(msgspec.Struct, frozen=True):
    topic: str  # имя топика (например "publicTrade.BTCUSDT")
    type: str  # тип пакета ("snapshot")
    ts: int  # время отправки пакета сервером (мс)
    data: list[TickItem]  # список сделок


class OrderItem(msgspec.Struct, frozen=True):
    orderId: str  # биржевой ID ордера (ext_id)
    orderLinkId: str  # наш доменный ID ордера (UUID)
    symbol: str  # тикер инструмента (например "BTCUSDT")
    side: str  # направление ("Buy" / "Sell")
    orderType: str  # тип заявки ("Market" / "Limit")
    stopOrderType: str  # тип триггера ("Stop", "TakeProfit", "StopLoss", "")
    price: str  # цена лимитного исполнения ("0" для маркета)
    qty: str  # общий объём заявки
    triggerPrice: str  # цена срабатывания условного/стоп ордера
    timeInForce: str  # срок действия ("GTC", "IOC", "FOK", "PostOnly")
    orderStatus: str  # статус ("New", "PartiallyFilled", "Filled", ...)
    rejectReason: str  # причина отклонения/отмены ("EC_NoError" если ок)
    reduceOnly: bool  # флаг только сокращения позиции
    createdTime: str = ""  # время создания ордера (мс)
    updatedTime: str = ""  # время последнего обновления ордера (мс)
    # по ws категория приходит, в http нет, надо брать из запроса
    category: str = ""  # категория рынка ("linear", "spot", "inverse")


class OrderMsg(msgspec.Struct, frozen=True):
    topic: str  # имя топика ("order")
    data: list[OrderItem]  # список обновлений по ордерам


class FillItem(msgspec.Struct, frozen=True):
    symbol: str  # тикер инструмента
    orderId: str  # биржевой ID родительского ордера
    orderLinkId: str  # наш доменный ID родительского ордера
    execId: str  # уникальный биржевой ID сделки/исполнения
    execType: str  # тип операции ("Trade", "Funding", "AdlTrade")
    side: str  # направление исполнения ("Buy" / "Sell")
    execPrice: str  # фактическая цена исполнения
    execQty: str  # исполненный объём в базовой валюте
    execFee: str  # комиссия (отрицательная при рибейте мейкера)
    execTime: str  # время исполнения сделки (мс в виде строки)
    # по ws категория приходит, в http нет, надо брать из запроса
    category: str = ""  # категория рынка ("linear", "spot", "inverse")


class FillMsg(msgspec.Struct, frozen=True):
    topic: str  # имя топика ("execution")
    data: list[FillItem]  # список исполнений (fills)


class BalanceItem(msgspec.Struct, frozen=True):
    coin: str  # код монеты ("USDT", "BTC", "SOL")
    walletBalance: str  # баланс кошелька без учёта нереализованного PnL
    equity: str  # собственные средства (walletBalance + unrealisedPnl)
    locked: str  # заморожено в активных спот-ордерах
    unrealisedPnl: str  # нереализованная прибыль/убыток по позициям


class BalanceMsg(msgspec.Struct, frozen=True):
    accountType: str  # тип аккаунта ("UNIFIED")
    coin: list[BalanceItem]  # балансы по отдельным монетам


class PositionItem(msgspec.Struct, frozen=True):
    symbol: str  # тикер инструмента ("BTCUSDT")
    side: str  # направление ("Buy", "Sell" или "" при нулевой позиции)
    size: str  # объём позиции в базовой валюте
    avgPrice: str  # средняя цена входа
    # по ws категория приходит, в http нет, надо брать из запроса
    category: str = ""  # категория рынка ("linear", "inverse")


class PositionMsg(msgspec.Struct, frozen=True):
    topic: str  # имя топика ("position")
    data: list[PositionItem]  # список обновлений по позициям
