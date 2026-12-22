import logging

import pytest

from dumbo_utils.logging import dlog, log


@pytest.fixture(autouse=True)
def root_level():
    previous = logging.root.level
    logging.root.setLevel(logging.INFO)
    yield
    logging.root.setLevel(previous)


def test_log_string(caplog):
    log(logging.INFO, lambda: "hello")
    assert caplog.messages == ["hello"]


def test_log_msg_and_args(caplog):
    log(logging.INFO, lambda: ("hello %s", ("world",)))
    assert caplog.messages == ["hello world"]


def test_log_msg_args_and_kwargs(caplog):
    log(logging.INFO, lambda: ("hello %s", ("world",), {"extra": {"foo": "bar"}}))
    assert caplog.messages == ["hello world"]
    assert caplog.records[0].foo == "bar"


def test_log_below_level_does_not_call_func(caplog):
    def func():
        raise AssertionError("should not be called")

    log(logging.DEBUG, func)
    assert caplog.messages == []


def test_dlog(caplog):
    dlog(logging.INFO, lambda: "hello")
    assert caplog.messages == (["hello"] if __debug__ else [])


@pytest.mark.parametrize("data, error", [
    (42, TypeError),
    (("only one",), ValueError),
    (("a", (), {}, "extra"), ValueError),
    ((42, ()), TypeError),
    (("msg", 42), TypeError),
    (("msg", (), "not a dict"), TypeError),
])
def test_log_invalid_input(data, error):
    with pytest.raises(error):
        log(logging.INFO, lambda: data)


@pytest.mark.parametrize("args", ["ab", b"ab"])
def test_log_rejects_string_args(args):
    with pytest.raises(TypeError):
        log(logging.INFO, lambda: ("%s-%s", args))


def test_log_does_not_call_func_when_logging_disabled(caplog):
    def func():
        raise AssertionError("should not be called")

    logging.disable(logging.CRITICAL)
    try:
        log(logging.INFO, func)
    finally:
        logging.disable(logging.NOTSET)
    assert caplog.messages == []
