# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import sys

import click

from avin.app.cli.data import data
from avin.app.cli.instruments import instruments
from avin.app.cli.live import live
from avin.runtime.context import Context
from avin.workspace.log import setup_logging
from avin.workspace.root import Workspace


@click.group()
@click.pass_context
def cli(click_ctx: click.Context) -> None:
    """AVIN command line interface."""

    if click_ctx.invoked_subcommand in ("init", "new"):
        return

    wsp = Workspace.open()
    ctx = Context(wsp)
    setup_logging(wsp)

    click_ctx.obj = ctx


cli.add_command(instruments)  # TODO: убрать под капот в data на автомат?
cli.add_command(data)
cli.add_command(live)


def main() -> None:
    try:
        cli()
    except Exception as exc:
        click.ClickException(str(exc)).show()
        sys.exit(1)


if __name__ == "__main__":
    main()
