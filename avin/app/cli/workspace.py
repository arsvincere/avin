# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

import click

from avin.workspace.root import Workspace


@click.command("init")
def init() -> None:
    """Initialize a new AVIN workspace in the current directory."""

    Workspace.setup_cli_log()
    if Workspace.init():
        click.echo(f"Initialized AVIN workspace in {Path.cwd()}")


@click.command("new")
@click.argument("name")
def new(name: str) -> None:
    """Create a new directory and initialize an AVIN workspace inside."""

    Workspace.setup_cli_log()
    if Workspace.new(name):
        target = (Path.cwd() / name).resolve()
        click.echo(f"Created AVIN workspace in {target}")
