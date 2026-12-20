# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from collections.abc import Sequence

from avin.core.id import Id
from avin.domain.account.account import Account
from avin.domain.market.venue import Venue
from avin.domain.order.order import AnyOrder


class GateRegistry:
    def __init__(self, venue: Venue) -> None:
        self._venue = venue
        self._account_id_to_ext: dict[Id, str] = {}
        self._account_ext_to_id: dict[str, Id] = {}
        self._orders: dict[Id, AnyOrder] = {}
        self._order_ext_to_id: dict[str, Id] = {}

    @property
    def account_ids(self) -> tuple[Id, ...]:
        return tuple(self._account_id_to_ext)

    @property
    def account_ext_ids(self) -> tuple[str, ...]:
        return tuple(self._account_ext_to_id)

    def register_accounts(self, accounts: Sequence[Account]) -> None:
        for account in accounts:
            if account.venue is not self._venue:
                raise ValueError(
                    f"Account {account.id} venue {account.venue} does not "
                    f"match registry venue {self._venue}"
                )

            existing_id = self._account_ext_to_id.get(account.ext_id)
            if existing_id is not None and existing_id != account.id:
                raise ValueError(
                    f"Account ext_id '{account.ext_id}' already bound to "
                    f"{existing_id}, got {account.id}"
                )

            existing_ext = self._account_id_to_ext.get(account.id)
            if existing_ext is not None and existing_ext != account.ext_id:
                raise ValueError(
                    f"Account id {account.id} already bound to "
                    f"'{existing_ext}', got '{account.ext_id}'"
                )

            self._account_id_to_ext[account.id] = account.ext_id
            self._account_ext_to_id[account.ext_id] = account.id

    def validate_account(self, account_id: Id) -> None:
        if account_id not in self._account_id_to_ext:
            raise ValueError(
                f"Unknown account id {account_id} for venue {self._venue}"
            )

    def account_id(self, ext_id: str) -> Id:
        id = self._account_ext_to_id.get(ext_id)
        if id is None:
            raise ValueError(
                f"Unknown account ext id {ext_id} for venue {self._venue}"
            )

        return id

    def account_ext_id(self, account_id: Id) -> str:
        self.validate_account(account_id)
        return self._account_id_to_ext[account_id]

    def register_order(self, order: AnyOrder) -> None:
        if order.venue is not self._venue:
            raise ValueError(
                f"Order {order.id} venue {order.venue} does not match "
                f"registry venue {self._venue}"
            )

        if order.account_id not in self._account_id_to_ext:
            raise ValueError(
                f"Order {order.id} references unknown account "
                f"{order.account_id}"
            )

        self._orders[order.id] = order
        if order.ext_id is not None:
            self._order_ext_to_id[order.ext_id] = order.id

    def order(self, order_id: Id) -> AnyOrder | None:
        return self._orders.get(order_id)

    def order_by_ext_id(self, ext_id: str) -> AnyOrder | None:
        order_id = self._order_ext_to_id.get(ext_id)
        if order_id is None:
            return None

        return self._orders.get(order_id)

    def clear(self) -> None:
        self._account_id_to_ext.clear()
        self._account_ext_to_id.clear()
        self._orders.clear()
        self._order_ext_to_id.clear()
