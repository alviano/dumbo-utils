# Changelog

All notable changes to dumbo-utils. Versions follow [semantic versioning](https://semver.org/); while the major
version is 0, a minor bump (0.5 → 0.6) may break compatibility.

Each release section is published as the GitHub release notes, so keep the `## [x.y.z] - YYYY-MM-DD` headings.


## [0.6.0] - Unreleased

valid8 is no longer a dependency: `dumbo_utils.validation.validate` is now implemented in this package, and every
validation error raised by dumbo-utils is a `ValueError`.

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
| `from valid8 import ...` in your own code | dumbo-utils no longer installs valid8 | add `valid8` to your own dependencies, or switch to `dumbo_utils.validation` |

### Changed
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
