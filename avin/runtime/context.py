# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.service.facade import Service
from avin.workspace.root import Workspace


class Context:
    def __init__(self, wsp: Workspace) -> None:
        self._wsp = wsp
        self._svc = Service(wsp)

    @property
    def wsp(self) -> Workspace:
        return self._wsp

    @property
    def svc(self) -> Service:
        return self._svc

    @classmethod
    def default(cls) -> Context:
        return cls(Workspace.open())
