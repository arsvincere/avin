# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘


from avin.core.id import Id
from avin.domain.account.venue import Venue


class PortRegistry:
    def __init__(self, venue: Venue) -> None:
        self._venue = venue
        self._account_id_to_ext: dict[Id, str] = {}
        self._account_ext_to_id: dict[str, Id] = {}

    @property
    def account_ids(self) -> tuple[Id, ...]:
        return tuple(self._account_id_to_ext)

    @property
    def account_ext_ids(self) -> tuple[str, ...]:
        return tuple(self._account_ext_to_id)

    def register(self, id: Id, ext_id: str) -> None:
        existing_id = self._account_ext_to_id.get(ext_id)
        if existing_id is not None and existing_id != id:
            raise ValueError(
                f"Account ext_id '{ext_id}' already bound to "
                f"{existing_id}, got {id}"
            )

        existing_ext = self._account_id_to_ext.get(id)
        if existing_ext is not None and existing_ext != ext_id:
            raise ValueError(
                f"Account id {id} already bound to "
                f"'{existing_ext}', got '{ext_id}'"
            )

        self._account_id_to_ext[id] = ext_id
        self._account_ext_to_id[ext_id] = id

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

    def clear(self) -> None:
        self._account_id_to_ext.clear()
        self._account_ext_to_id.clear()
