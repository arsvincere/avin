# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.runtime.context import Context
from avin.service.facade import Service
from avin.workspace.root import Workspace
from tests._fixtures.workspace import write_workspace_files


def test_context_init_and_default(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    Workspace._reset()
    write_workspace_files(tmp_path)
    monkeypatch.setenv("AVIN_WORKSPACE", str(tmp_path))

    try:
        ctx = Context.default()
        assert isinstance(ctx.wsp, Workspace)
        assert ctx.wsp.dirs.root == tmp_path.resolve()
        assert isinstance(ctx.svc, Service)
    finally:
        Workspace._reset()
