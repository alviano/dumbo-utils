import io
import logging
import subprocess
import sys

from rich.logging import RichHandler

from dumbo_utils.console import confirm, console, log, prompt


def run_python(code: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                          env={"COLUMNS": "200", "PATH": ""})


def test_import_does_not_configure_the_root_logger():
    result = run_python("import logging, dumbo_utils.console; print(logging.getLogger().handlers)")
    assert result.stdout.strip() == "[]"


def test_log_prints_through_the_console():
    with console.capture() as capture:
        log.warning("something [bold]odd[/bold]")
    assert "WARNING" in capture.get() and "something odd" in capture.get()


def test_log_has_one_rich_handler_and_does_not_propagate():
    assert sum(isinstance(handler, RichHandler) for handler in log.handlers) == 1
    assert not log.propagate


def test_log_respects_the_root_level():
    result = run_python("from dumbo_utils.console import log; log.info('hidden'); log.warning('shown')")
    assert "shown" in result.stdout and "hidden" not in result.stdout


def test_setup_logging_sends_root_logging_through_rich():
    result = run_python(
        "import logging\n"
        "from dumbo_utils.console import setup_logging\n"
        "setup_logging('INFO')\n"
        "setup_logging()\n"  # a second call does not add another handler
        "logging.info('hello from root')\n"
        "print(len(logging.getLogger().handlers), type(logging.getLogger().handlers[0]).__name__)\n"
    )
    assert "INFO" in result.stdout and "hello from root" in result.stdout
    assert result.stdout.strip().endswith("1 RichHandler")


def test_setup_logging_keeps_existing_configuration_unless_forced():
    result = run_python(
        "import logging, sys\n"
        "logging.basicConfig(stream=sys.stderr, format='plain:%(message)s')\n"
        "from dumbo_utils.console import setup_logging\n"
        "setup_logging()\n"
        "logging.warning('kept')\n"
        "setup_logging(force=True)\n"
        "logging.warning('forced')\n"
    )
    assert "plain:kept" in result.stderr
    assert "forced" in result.stdout and "forced" not in result.stderr


def test_setup_logging_level():
    previous_handlers, previous_level = logging.root.handlers[:], logging.root.level
    try:
        from dumbo_utils.console import setup_logging
        setup_logging(logging.DEBUG, force=True)
        assert logging.root.level == logging.DEBUG
    finally:
        logging.root.handlers[:] = previous_handlers
        logging.root.setLevel(previous_level)


def test_prompt_and_confirm():
    assert prompt.ask("Your name", stream=io.StringIO("Ada\n")) == "Ada"
    assert confirm.ask("Continue?", stream=io.StringIO("y\n")) is True
    assert confirm.ask("Continue?", stream=io.StringIO("n\n")) is False
    assert prompt.ask("Color", choices=["red", "blue"], stream=io.StringIO("blue\n")) == "blue"
    assert prompt.ask("Optional", default=None, stream=io.StringIO("x\n")) == "x"


def test_prompt_and_confirm_use_the_shared_console():
    with console.capture() as capture:
        prompt.ask("Your name", stream=io.StringIO("Ada\n"))
        confirm.ask("Continue?", stream=io.StringIO("y\n"))
    assert "Your name" in capture.get() and "Continue?" in capture.get()


def test_prompt_on_another_console():
    from rich.console import Console

    other = Console(file=io.StringIO())
    with console.capture() as capture:
        assert prompt.ask("Elsewhere", console=other, stream=io.StringIO("x\n")) == "x"
    assert "Elsewhere" not in capture.get()
    assert "Elsewhere" in other.file.getvalue()
