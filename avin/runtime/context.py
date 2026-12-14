# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.runtime.mode import RunMode
from avin.service.facade import Service
from avin.workspace.root import Workspace


class Context:
    def __init__(self, wsp: Workspace, mode: RunMode) -> None:
        self._wsp = wsp
        self._svc = Service(wsp)
        self._mode = mode

    @property
    def wsp(self) -> Workspace:
        return self._wsp

    @property
    def svc(self) -> Service:
        return self._svc

    @property
    def mode(self) -> RunMode:
        return self._mode

    @classmethod
    def lab(cls, wsp: Workspace) -> Context:
        return cls(wsp, RunMode.LAB)

    @classmethod
    def live(cls, wsp: Workspace) -> Context:
        return cls(wsp, RunMode.LIVE)
