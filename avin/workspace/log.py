# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging
import sys
from logging.handlers import TimedRotatingFileHandler

from avin.workspace.root import Workspace


def setup_workspace_logging(workspace: Workspace) -> logging.Logger:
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


def setup_cli_logging(level: int = logging.INFO) -> logging.Logger:
    logger = _reset_logger()
    logger.setLevel(level)
    _setup_console(logger, level)

    return logger


# ── Internal ────────────────────────────────────────────────────────────────


def _reset_logger() -> logging.Logger:
    logger = logging.getLogger(_LOGGER_NAME)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()

    logger.disabled = False
    logger.propagate = False
    return logger


def _setup_console(logger: logging.Logger, level: int) -> None:
    console_formatter = _ColorFormatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
        use_color=sys.stdout.isatty(),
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


class _ColorFormatter(logging.Formatter):
    def __init__(self, fmt: str, datefmt: str, *, use_color: bool) -> None:
        super().__init__(fmt, datefmt=datefmt)
        self._use_color = use_color

    def format(self, record: logging.LogRecord) -> str:
        text = super().format(record)
        if not self._use_color:
            return text

        color = _COLORS.get(record.levelno)
        if color is None:
            return text

        if record.levelno == logging.DEBUG:
            return f"{color}{text}{_RESET}"

        tag = f"[{record.levelname}]"
        colored_tag = f"[{color}{record.levelname}{_RESET}]"
        return text.replace(tag, colored_tag, 1)


_LOGGER_NAME = "avin"
_LEVEL_MAP: dict[str, int] = {
    "critical": logging.CRITICAL,
    "error": logging.ERROR,
    "warning": logging.WARNING,
    "info": logging.INFO,
    "debug": logging.DEBUG,
}
_RESET = "\033[0m"
_COLORS: dict[int, str] = {
    logging.DEBUG: "\033[90m",  # серый
    logging.INFO: "\033[32m",  # зелёный
    logging.WARNING: "\033[33m",  # жёлтый
    logging.ERROR: "\033[31m",  # красный
    logging.CRITICAL: "\033[1;91m",  # ярко-красный жирный
}
