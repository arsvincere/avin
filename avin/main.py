# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import sys

import click

from avin.app.cli.data import data
from avin.app.cli.instruments import instruments
from avin.app.cli.live import live
from avin.app.cli.workspace import init, new
from avin.workspace.root import Workspace


@click.group()
@click.option(
    "--debug",
    is_flag=True,
    default=True,
    help="Show full traceback on errors.",
)
@click.pass_context
def cli(click_ctx: click.Context, debug: bool) -> None:
    """\b
      __   _    _  ___  __   _
     /__\\   \\  /    |   | \\  |
    |    |   \\/    _|_  |  \\_|
    """

    click_ctx.meta["debug"] = debug
    if click_ctx.invoked_subcommand in ("init", "new"):
        return

    click_ctx.obj = Workspace.open()


cli.add_command(init)
cli.add_command(new)
cli.add_command(instruments)
cli.add_command(data)
cli.add_command(live)


def main() -> None:
    try:
        cli(standalone_mode=False)
    except click.ClickException as exc:
        exc.show()
        sys.exit(exc.exit_code)
    except click.Abort:
        click.echo("Aborted!", err=True)
        sys.exit(1)
    except Exception as exc:
        if "--debug" in sys.argv:
            raise
        click.ClickException(str(exc)).show()
        sys.exit(1)


if __name__ == "__main__":
    main()
