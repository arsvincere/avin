# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
import sys
from logging.handlers import TimedRotatingFileHandler

from avin.workspace.root import Workspace

_LOGGER_NAME = "avin"

_LEVEL_MAP: dict[str, int] = {
    "off": logging.CRITICAL + 10,
    "critical": logging.CRITICAL,
    "error": logging.ERROR,
    "warning": logging.WARNING,
    "info": logging.INFO,
    "debug": logging.DEBUG,
}


def setup_logging(workspace: Workspace) -> logging.Logger:
    logger = logging.getLogger(_LOGGER_NAME)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()

    level_name = workspace.cfg.log.level
    if level_name == "off":
        logger.disabled = True
        return logger

    level = _LEVEL_MAP[level_name]

    logger.disabled = False
    logger.propagate = False
    logger.setLevel(level)

    _setup_console(logger, level)
    _setup_file(logger, level, workspace)

    return logger


def _setup_console(logger: logging.Logger, level: int) -> None:
    console_formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(console_formatter)

    logger.addHandler(console_handler)


def _setup_file(logger: logging.Logger, level: int, ws: Workspace) -> None:
    log_dir = ws.dirs.log
    log_dir.mkdir(parents=True, exist_ok=True)

    file_formatter = logging.Formatter(
        "%(module)s: %(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = TimedRotatingFileHandler(
        filename=log_dir / "avin.log",
        when="midnight",
        interval=1,
        backupCount=ws.cfg.log.history,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(file_formatter)

    logger.addHandler(file_handler)
