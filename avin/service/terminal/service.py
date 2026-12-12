# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Any

import msgspec

from avin.domain.instrument.instrument_id import InstrumentId
from avin.storage.terminal import TerminalStorage
from avin.workspace.terminal.session import TerminalSessionData


class TerminalService:
    def __init__(self, storage: TerminalStorage) -> None:
        self._storage = storage

    def is_exist(self, name: str) -> bool:
        return self._storage.is_exist(name)

    def sessions(self) -> list[str]:
        return self._storage.names()

    def save(self, session: TerminalSessionData) -> None:
        raw = msgspec.json.encode(session, enc_hook=_enc_hook)
        formatted = msgspec.json.format(raw, indent=2)
        self._storage.save(session.name, formatted)

    def load(self, name: str) -> TerminalSessionData:
        raw = self._storage.load(name)
        return msgspec.json.decode(
            raw,
            type=TerminalSessionData,
            dec_hook=_dec_hook,
        )

    def delete(self, name: str) -> None:
        self._storage.delete(name)


def _enc_hook(obj: Any) -> Any:
    match obj:
        case InstrumentId():
            return str(obj)

        case _:
            raise NotImplementedError(
                f"Objects of type {type(obj).__name__} are not supported"
            )


def _dec_hook(cls: type[Any], obj: Any) -> Any:
    if cls is InstrumentId:
        assert isinstance(obj, str)
        return InstrumentId.parse(obj)

    raise NotImplementedError(
        f"Objects of type {cls.__name__} are not supported"
    )
