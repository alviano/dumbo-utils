# dumbo-utils

Different utilities to be reused in other projects


# Prerequisites

- Python 3.13+



## Install

Add to your project with
```bash
$ poetry add dumbo-utils
```

See [CHANGELOG.md](https://github.com/alviano/dumbo-utils/blob/main/CHANGELOG.md) for what changed in each version, and how to migrate across breaking changes.


## Usage

### Bounded integers

Subclass `BoundedInteger` with the bounds as class keywords to get an immutable, ordered value object with a single `value` field. Type checkers (pyright, mypy, PyCharm) understand these classes: they flag `Percentage(5.5)` or `Percentage(1) + 0.5` before the code runs.

```python
from dumbo_utils.primitives import BoundedInteger


class Percentage(BoundedInteger, min_value=0, max_value=100):
    pass


p = Percentage(42)
assert p.value == 42
assert int(p) == 42
assert str(p) == "42"
assert f"{p:03d}" == "042"
assert Percentage.parse("7") == Percentage(7)
assert Percentage.min_value() == 0 and Percentage.max_value() == 100

# arithmetic works with instances and plain ints, and results are validated too
assert p + 8 == Percentage(50)
assert 8 + p == Percentage(50)
assert p - Percentage(2) == Percentage(40)
assert 2 * p == Percentage(84)

# invalid values raise ValueError: out of bounds, not an int (floats, bools, None, ...)
for invalid in [101, -1, 5.5, True, None]:
    try:
        Percentage(invalid)
    except ValueError:
        pass

# operands other than ints and the same class raise TypeError
try:
    p * 0.5
except TypeError:
    pass
```

Add your own checks with `__post_init__`; they run after the inherited checks, so there is no need to call `super().__post_init__()`. Subclasses inherit the bounds, or narrow them.

```python
from dumbo_utils.primitives import BoundedInteger
from dumbo_utils.validation import validate


class Percentage(BoundedInteger, min_value=0, max_value=100):
    pass


class EvenPercentage(Percentage):
    def __post_init__(self):
        validate("value", self.value % 2, equals=0)


class SmallEvenPercentage(EvenPercentage, max_value=10):
    pass


EvenPercentage(42)
SmallEvenPercentage(8)
for invalid in [lambda: EvenPercentage(43), lambda: SmallEvenPercentage(12)]:
    try:
        invalid()
    except ValueError:
        pass
```

### Bounded strings

`BoundedString` works the same way for strings, with length bounds and an optional regex that must match the whole string.

```python
from dumbo_utils.primitives import BoundedString


class Identifier(BoundedString, min_length=1, max_length=32, pattern=r"[a-z][a-z0-9_]*"):
    pass


name = Identifier("my_var1")
assert name.value == "my_var1"
assert str(name) == "my_var1"
assert len(name) == 7
assert Identifier.of("x") < Identifier.of("y")

for invalid in ["", "1abc", "MyVar", "a" * 33]:
    try:
        Identifier(invalid)
    except ValueError:
        pass
```

### Decorators

The decorators `@bounded_integer` and `@bounded_string` are kept for compatibility: they turn the decorated class into a subclass of `BoundedInteger` or `BoundedString`, with the same behavior. Type checkers cannot see through them, so prefer subclassing in new code.

```python
from dumbo_utils.primitives import BoundedInteger, bounded_integer


@bounded_integer(min_value=0, max_value=100)
class Percentage:
    pass


assert issubclass(Percentage, BoundedInteger)
assert Percentage(42) + 8 == Percentage(50)
```

### Private constructors

`PrivateKey` lets a class reject direct construction, so instances can only be built through its factory methods. In a dataclass, annotate the key as `ClassVar` (or leave it unannotated): with any other annotation, such as `Final`, it becomes a field, and callers could pass a forged key through `__init__`.

```python
import dataclasses
from dataclasses import InitVar
from typing import Any, ClassVar

from dumbo_utils.primitives import PrivateKey


@dataclasses.dataclass(frozen=True)
class Token:
    value: str
    key: InitVar[Any]
    __key: ClassVar[PrivateKey] = PrivateKey()  # ClassVar, so it is not a field

    def __post_init__(self, key: Any):
        self.__key.validate(key)

    @staticmethod
    def generate() -> "Token":
        return Token("secret", key=Token.__key)


Token.generate()
try:
    Token("forged", key=object())
except ValueError:
    pass  # Invalid call to private method
```

### Positive integers or unbounded

`PositiveIntegerOrUnbounded` is either a positive integer or "unbounded", which is greater than any integer.

```python
from dumbo_utils.primitives import PositiveIntegerOrUnbounded

limit = PositiveIntegerOrUnbounded.of(10)
no_limit = PositiveIntegerOrUnbounded.of_unbounded()

assert limit.is_int and limit.int_value == 10
assert no_limit.is_unbounded and str(no_limit) == "unbounded"
assert limit < no_limit
assert limit + 5 == PositiveIntegerOrUnbounded.of(15)
assert limit + no_limit == no_limit
assert no_limit.greater_than(1_000_000)
```

### Validation

`validate(name, value, **checks)` raises `ValidationError` if `value` fails any check. `ValidationError` is always a `ValueError`: also for `None`, and when a comparison or a custom check raises (the original exception is kept as `__cause__`). The checks follow [valid8](https://smarie.github.io/python-valid8/)'s `validate`, so code written for it keeps working:

- values: `equals`, `is_in`, `contains`, `subset_of`, `superset_of`, `instance_of`, `subclass_of`
- ranges: `min_value`, `max_value` (with `min_strict` / `max_strict`)
- lengths: `length`, `min_len`, `max_len`, `empty`
- `custom`: a function, a `(function, help_msg)` tuple, or a list of them; a function passes if it returns `True` or `None`
- `None` is rejected unless `enforce_not_none=False`, which skips the checks above for `None` but still runs `custom`
- `help_msg` is prepended to the message and formatted with any extra keyword arguments and with `var_name` / `var_value`

`pattern` builds a check from a regex that must match the whole string (anything that is not a string fails).

```python
from dumbo_utils.validation import ValidationError, pattern, validate

validate("age", 42, min_value=0, max_value=150)
validate("code", "AB12", custom=pattern(r"[A-Z]{2}[0-9]{2}"))
validate("level", "debug", is_in=["debug", "info"], help_msg="Unknown log level")

try:
    validate("code", "AB123", custom=pattern(r"[A-Z]{2}[0-9]{2}"), help_msg="Bad {what}", what="product code")
except ValidationError as error:
    assert str(error).startswith("Bad product code. Error validating [code='AB123']")
    assert isinstance(error, ValueError)
```

### Lazy logging

`log(level, func)` calls `func` only if `level` is enabled, so expensive messages cost nothing when they are not logged. `func` returns a message, `(msg, args)` or `(msg, args, kwargs)`. `dlog` does the same, but only when Python runs without `-O`.

```python
import logging

from dumbo_utils.logging import dlog, log

data = list(range(1000))

log(logging.INFO, lambda: "starting")
log(logging.INFO, lambda: ("processed %d items", (len(data),)))
log(logging.INFO, lambda: ("total %d", (sum(data),), {"extra": {"source": "example"}}))
dlog(logging.DEBUG, lambda: f"items: {data}")  # only built if DEBUG is enabled
```

### Console

`dumbo_utils.console` provides a shared [rich](https://rich.readthedocs.io/) console with prompts, and a `log` logger that prints through it. Importing the module does not touch the root logger; call `setup_logging()` once at startup to send all logging (e.g. `logging.info(...)`) through rich as well.

```python
import logging

from dumbo_utils.console import confirm, console, log, prompt, setup_logging

setup_logging(logging.INFO)  # optional: also print the root logger's messages through rich

console.print("[bold green]Hello![/bold green]")
log.warning("something [italic]looks[/italic] odd")
logging.info("printed through rich too, thanks to setup_logging")

name = prompt.ask("Your name")
if confirm.ask("Continue?"):
    console.print(f"Welcome, {name}")
```

### Attribute dictionaries

`Bunch` is a `dict` whose keys can also be read, set and deleted as attributes.

```python
from dumbo_utils.objects import Bunch

config = Bunch(host="localhost", port=8080)
assert config.host == "localhost"
config.debug = True
assert config["debug"] is True
del config.port
assert sorted(config.keys()) == ["debug", "host"]
```

### Files next to your code

`load_file(__file__, path)` reads a UTF-8 file relative to the module that calls it, which is handy for templates or data shipped with a package.

```python
from dumbo_utils.files import load_file

template = load_file(__file__, "templates/page.html")
```

### Objects in URLs

`compress_object_for_url` serializes a JSON-compatible object into a compact string to put in a URL. It appends `%21` (an encoded `!`) by default; pass `suffix` to change it. `decompress_object_from_url` turns the string back into the object, and raises `ValueError` if it is not valid.

```python
from dumbo_utils.url import compress_object_for_url, decompress_object_from_url

assert compress_object_for_url({"foo": "bar"}) == "eJxLrfTKTTKyyPTP9MqMjPDMTAu0tQUASdgGyg==%21"
assert compress_object_for_url({"foo": "bar"}, suffix="") == "eJxLrfTKTTKyyPTP9MqMjPDMTAu0tQUASdgGyg=="
assert decompress_object_from_url("eJxLrfTKTTKyyPTP9MqMjPDMTAu0tQUASdgGyg==%21") == {"foo": "bar"}
```


## Development

Run the checks that CI runs with
```bash
$ poetry install
$ poetry run ruff check .
$ poetry run pyright
$ poetry run pytest
```
pyright checks the library and `tests/test_typing.py`, which fails if type checkers stop understanding the bounded classes.

To release a new version:
1. Describe the changes in a `## [<new-version>] - YYYY-MM-DD` section of `CHANGELOG.md`, with migration notes for anything that breaks compatibility.
2. Bump the version, commit, and push a matching tag:
   ```bash
   $ poetry version <new-version>
   $ git commit -am "Release <new-version>"
   $ git tag v<new-version>
   $ git push origin main v<new-version>
   ```

GitHub Actions runs the tests, checks that the tag matches the version and that `CHANGELOG.md` has a dated section for it, builds the package, publishes it on PyPI, and creates a GitHub release with that section as release notes.
