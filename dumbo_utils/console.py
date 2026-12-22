"""A shared rich console with prompts, and a `log` logger that prints through it.

Importing this module does not configure the root logger: call `setup_logging()` to send all logging through rich.
"""
import logging

from rich.console import Console
from rich.logging import RichHandler
from rich.prompt import Confirm, Prompt

console = Console()
prompt = Prompt(console=console)
confirm = Confirm(console=console)


def _rich_handler() -> RichHandler:
    handler = RichHandler(console=console, markup=True, rich_tracebacks=True)
    handler.setFormatter(logging.Formatter("%(message)s", datefmt="[%X]"))
    return handler


log = logging.getLogger("rich")
if not any(isinstance(handler, RichHandler) for handler in log.handlers):
    log.addHandler(_rich_handler())
log.propagate = False  # log has its own rich handler: avoid printing twice when the root logger uses rich too


def setup_logging(level: int | str | None = None, *, force: bool = False) -> None:
    """Send the messages of the root logger (and so of `logging.info(...)` and similar) through rich.

    Importing this module used to do this; call it once at startup instead. Like `logging.basicConfig`, it does
    nothing if the root logger already has handlers, unless `force=True`. `level` sets the level of the root logger.
    """
    logging.basicConfig(format="%(message)s", datefmt="[%X]", handlers=[_rich_handler()], force=force)
    if level is not None:
        logging.getLogger().setLevel(level)
