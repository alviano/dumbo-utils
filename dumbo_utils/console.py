"""A shared rich console with prompts, and a `log` logger that prints through it.

Importing this module does not configure the root logger: call `setup_logging()` to send all logging through rich.
"""
import logging
from typing import Any, TextIO, overload

from rich.console import Console
from rich.logging import RichHandler
from rich.prompt import Confirm, Prompt, PromptBase
from rich.text import TextType

console = Console()


class SharedConsolePrompt[T]:
    """Ask questions on the shared `console`, with the same arguments as rich's `Prompt.ask`.

    rich's `ask` is a class method, so calling it on a `Prompt(console=...)` instance ignores that console.
    """

    def __init__(self, prompt_class: type[PromptBase[T]]) -> None:
        self.prompt_class = prompt_class

    @overload
    def ask[D](self, prompt: TextType = "", *, console: Console | None = None, password: bool = False,
               choices: list[str] | None = None, case_sensitive: bool = True, show_default: bool = True,
               show_choices: bool = True, default: D, stream: TextIO | None = None) -> T | D: ...

    @overload
    def ask(self, prompt: TextType = "", *, console: Console | None = None, password: bool = False,
            choices: list[str] | None = None, case_sensitive: bool = True, show_default: bool = True,
            show_choices: bool = True, stream: TextIO | None = None) -> T: ...

    def ask(self, prompt: TextType = "", *, console: Console | None = None, **kwargs: Any) -> Any:
        return self.prompt_class.ask(prompt, console=console if console is not None else _shared_console(),
                                     **kwargs)


def _shared_console() -> Console:
    return console


prompt = SharedConsolePrompt(Prompt)
confirm = SharedConsolePrompt(Confirm)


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
