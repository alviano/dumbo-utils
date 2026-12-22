# Changelog

All notable changes to dumbo-utils. Versions follow [semantic versioning](https://semver.org/); while the major
version is 0, a minor bump (0.5 → 0.6) may break compatibility.

Each release section is published as the GitHub release notes, so keep the `## [x.y.z] - YYYY-MM-DD` headings.


## [0.7.2] - 2026-12-22

### Changed
- Creating bounded values and doing arithmetic on them is about 5-7x faster: valid values are checked inline, and
  `validate()` only runs to build the error for invalid ones (errors and messages are unchanged).
- `dumbo_utils.__version__` is computed on first access, so importing modules that do not use typeguard (e.g.
  `dumbo_utils.console`, `dumbo_utils.url`) no longer imports `importlib.metadata` (about 15-25 ms less).
- `PositiveIntegerOrUnbounded` is 20-40x faster: it checks its arguments itself instead of through
  `@typeguard.typechecked`, and still raises `typeguard.TypeCheckError` with the same messages for wrong types.
  Importing `dumbo_utils.primitives` is about 40 ms faster as a result.
- `PrivateKey.validate` returns immediately for the right key.


## [0.7.1] - 2026-12-22

### Fixed
- `dumbo_utils.console.prompt` and `confirm` ignored the shared `console` (rich's `Prompt.ask` is a class method),
  so questions were not captured, recorded or redirected with it. They now ask on the shared console, unless
  `console=` is passed, and keep rich's return types.

### Changed
- `prompt` and `confirm` are `SharedConsolePrompt` objects wrapping rich's `Prompt` and `Confirm` instead of
  instances of them; `ask` takes the same arguments.
- Tested on Python 3.15, and with the oldest dependency versions allowed (`rich` 14.3.3, `typeguard` 4.5.1).


## [0.7.0] - 2026-12-22

Importing `dumbo_utils.console` no longer configures the root logger; rich 15 is supported.

### Migrating from 0.6

| Search for | Why it breaks | Change it to |
|---|---|---|
| `import dumbo_utils.console` / `from dumbo_utils.console import ...` in a program that relies on it to print `logging.info(...)`, `logging.warning(...)` or `dumbo_utils.logging.log(...)` messages through rich | the import no longer calls `logging.basicConfig`; root logging falls back to Python's defaults | call `dumbo_utils.console.setup_logging()` once at startup (pass a level to also set the root level) |
| handlers attached to the root logger expecting messages of `dumbo_utils.console.log` | `log` has its own rich handler and no longer propagates to the root logger | add the handlers to `logging.getLogger("rich")`, or set `log.propagate = True` |
| `repr()` of `PositiveIntegerOrUnbounded`, or its field `_PositiveIntegerOrUnbounded__value` | the field is now `_value`, and the repr is `PositiveIntegerOrUnbounded.of(3)` / `PositiveIntegerOrUnbounded.of_unbounded()` | use `int_value`, `is_int` and `is_unbounded` |
| a `PrivateKey` stored in a dataclass as `__key: Final = PrivateKey()` (the pattern shown in the 0.6 README) | an annotated attribute other than `ClassVar` is a dataclass field, so callers can pass a forged key through `__init__` | `__key: ClassVar[PrivateKey] = PrivateKey()`, or no annotation |

### Added
- `dumbo_utils.console.setup_logging(level=None, *, force=False)`, to send root logging through rich.
- `dumbo_utils.url.decompress_object_from_url`, the inverse of `compress_object_for_url`.
- `dumbo_utils.__version__`.
- `License-Expression: Apache-2.0` in the package metadata.

### Changed
- Importing `dumbo_utils.console` no longer changes the root logger; `log` prints through its own rich handler.
- `rich` 15 is allowed (`rich>=14.3.3,<16`).
- `PositiveIntegerOrUnbounded` stores its value in `_value`, has a readable repr, and its `int_value` of an
  unbounded value raises `ValueError` saying so.
- `pyproject.toml` uses the standard `[project]` table.

### Fixed
- The `PrivateKey` example in the README stored the key in a dataclass field, which let callers bypass it.


## [0.6.0] - 2026-12-22

Bounded types are now classes that type checkers understand: `class Percentage(BoundedInteger, min_value=0,
max_value=100)`; the decorators still work. valid8 is no longer a dependency: `dumbo_utils.validation.validate` is now
implemented in this package, and every validation error raised by dumbo-utils is a `ValueError`.

### Migrating from 0.5

Search your code for these patterns. Each one may need a change; code not covered by tests will not fail loudly.

| Search for | Why it breaks | Change it to |
|---|---|---|
| `except valid8.ValidationError`, or `except ValidationError` where `ValidationError` is imported from `valid8`, around calls into dumbo-utils (bounded types, `PrivateKey`, `PositiveIntegerOrUnbounded`, `dumbo_utils.validation.validate`) | dumbo-utils raises its own `dumbo_utils.validation.ValidationError`, which is not a subclass of valid8's | `except ValueError`, or `except dumbo_utils.validation.ValidationError` |
| `pytest.raises(TypeError)` or `except TypeError` around `validate(...)` with a `None` value, around bounded types given `None` or a wrong type, or around `PrivateKey.validate(None)` | these now raise `ValidationError`, a `ValueError` (valid8 raised a `TypeError` for `None` and when a check crashed) | `pytest.raises(ValueError)` / `except ValueError` |
| tests that compare the text of validation errors, e.g. `match="TooSmall"`, `"ValueIsNone"`, `"Wrong value"` | messages are worded differently, e.g. `Error validating [x=4]. x >= 5 does not hold for x=4.` | match the new text, or only the exception type |
| bounded integers built from floats or bools, e.g. `Percentage(5.5)`, `Percentage(True)`, `Percentage.of(2.7)`, `Percentage(10) * 0.5` | values must be `int` (not `bool`); `of`/`parse` no longer truncate floats; arithmetic only accepts ints and the same class | pass ints: `Percentage(int(x))`, `Percentage.of(round(x))` |
| bounded strings built from non-strings, e.g. `Name(123)` | values must be `str` | `Name(str(x))` |
| arithmetic between two different bounded classes, e.g. `Percentage(1) + Other(1)` | raises `TypeError: unsupported operand` | convert explicitly: `Percentage(1) + Other(1).value` |
| `PositiveIntegerOrUnbounded.of(True)` or `limit + True` | `bool` is rejected with `ValueError` | pass an `int` |
| `PrivateKey()` passed as the key to a private constructor | keys are compared by identity, so a fresh `PrivateKey()` is rejected (this only ever worked because of a bug) | use the factory methods of the class |
| classes decorated with `@bounded_string` that define `length` | `length` is reserved, like `parse` and `of` | rename the attribute |
| `log(level, lambda: (msg, "text"))` with a string as `args` | `args` must be a tuple or list | `(msg, ("text",))` |
| code that relies on `@bounded_integer` / `@bounded_string` returning the same class object it decorates, e.g. another decorator listed *below* it that registers the class, or attributes set on the class inside its body that refer to it | the decorators now return a new class, a subclass of `BoundedInteger` / `BoundedString` with the body of the decorated class | list such decorators *above* the bounded decorator, or switch to subclassing |
| `from valid8 import ...` in your own code | dumbo-utils no longer installs valid8 | add `valid8` to your own dependencies, or switch to `dumbo_utils.validation` |

Optional: replace `@bounded_integer(min_value=a, max_value=b)` on `class Foo:` with
`class Foo(BoundedInteger, min_value=a, max_value=b):` (likewise `@bounded_string(...)` with `BoundedString`) so that
type checkers understand the class. Behavior is the same.

### Added
- `BoundedInteger` and `BoundedString` base classes, configured with class keywords (`min_value` / `max_value`,
  `min_length` / `max_length` / `pattern`). Type checkers understand their constructor, methods and arithmetic, and
  catch wrong argument types, mixed classes and misspelled class keywords.
- Subclasses of bounded classes inherit the bounds or narrow them, and each level's `__post_init__` adds checks
  after the inherited ones.
- `py.typed` marker, so type checkers use the type hints of dumbo-utils in dependent projects.

### Changed
- `@bounded_integer` and `@bounded_string` return a subclass of `BoundedInteger` / `BoundedString` built from the
  decorated class; instances are also instances of the base class.
- `dumbo_utils.validation.validate` replaces valid8's `validate` and accepts the same keywords: `equals`, `is_in`,
  `contains`, `subset_of`, `superset_of`, `instance_of`, `subclass_of`, `min_value` / `max_value` (with
  `min_strict` / `max_strict`), `length`, `min_len`, `max_len`, `empty`, `custom`, `enforce_not_none`, `error_type`
  and `help_msg` (formatted with extra keyword arguments, `var_name` and `var_value`).
- `ValidationError` is always a `ValueError`, also for `None` and when a comparison or a custom check raises; the
  original exception is kept as `__cause__`.
- Bounded integers accept only `int` values (not `bool`) and bounded strings only `str` values.
- Arithmetic on bounded integers returns `NotImplemented` for operands other than ints and the same class.
- `of` and `parse` of bounded integers parse strings and reject floats instead of truncating them.
- `pattern(regex)` returns `False` for non-strings; `pattern(".*")` no longer accepts them.

### Fixed
- `PrivateKey` compared keys with `==`, so any fresh `PrivateKey()` could call a private constructor; it now checks
  identity and rejects `None` with `ValueError`.
- `log` no longer calls `func` when logging is disabled with `logging.disable()`.
- A user-defined `__format__` on a `@bounded_integer` class is kept instead of being overwritten.

### Removed
- Dependency on `valid8`.


## [0.5.1] - 2026-12-22

### Changed
- README with usage examples for every module, shown on PyPI.


## [0.5.0] - 2026-12-22

### Added
- `__radd__`, `__sub__` and `__rsub__` for bounded integers.
- `Bunch` supports attribute deletion.

### Fixed
- Unary minus on bounded integers raised `TypeError`.
- `log` rejected the `(msg, args)` and `(msg, args, kwargs)` forms whenever assertions were enabled.
- `Bunch` hid dict methods such as `keys`, `items` and `get`.
- `load_file` did not close the file; it now reads it as UTF-8.
- `log` raises `TypeError` / `ValueError` for invalid input instead of using asserts removed by `python -O`.

### Removed
- Unused dependencies `typer`, `distlib` and `dataclass-type-validator`; add them to your own project if you used
  them through dumbo-utils.


## Older versions

Versions before 0.5.0 have no changelog; see the git history.
