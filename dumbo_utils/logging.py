import logging
from collections.abc import Iterable


def log(level, func):
    if logging.root.isEnabledFor(level):
        data = func()
        args, kwargs = (), {}
        if type(data) is str:
            msg = data
        else:
            if not isinstance(data, Iterable):
                raise TypeError(f"func must return a str or a tuple, not {type(data).__name__}")
            data = list(data)
            if len(data) == 2:
                msg, args = data
            elif len(data) == 3:
                msg, args, kwargs = data
            else:
                raise ValueError(f"func must return (msg, args) or (msg, args, kwargs), not {len(data)} items")
        if type(msg) is not str:
            raise TypeError(f"msg must be a str, not {type(msg).__name__}")
        if isinstance(args, (str, bytes)) or not isinstance(args, Iterable):
            raise TypeError(f"args must be a tuple or list, not {type(args).__name__}")
        if not isinstance(kwargs, dict):
            raise TypeError(f"kwargs must be a dict, not {type(kwargs).__name__}")
        logging.log(level, msg, *args, **kwargs)  # noqa: LOG015 - log() is documented to use the root logger


def dlog(level, func):
    if __debug__:
        log(level, func)
