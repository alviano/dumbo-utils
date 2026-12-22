"""Inline validation, compatible with the subset of valid8's `validate` used across dumbo projects.

Every failed check raises `ValidationError`, which is always a `ValueError`: also for `None`, for wrong types,
and when a comparison or a custom check raises an exception (the original exception is chained as `__cause__`).
"""
import re
from collections.abc import Callable, Iterable
from typing import Any, NoReturn, cast

import typeguard

CustomCheck = Callable[[Any], Any]
CustomChecks = CustomCheck | tuple[CustomCheck, str] | Iterable[CustomCheck | tuple[CustomCheck, str]]


class ValidationError(ValueError):
    """Raised by `validate` when a value does not satisfy a check."""

    def __init__(self, name: str, value: Any, details: str, help_msg: str | None = None,
                 context: dict[str, Any] | None = None):
        self.name = name
        self.value = value
        self.details = details
        self.help_msg = help_msg
        self.context = dict(context or {})
        prefix = f"{help_msg}. " if help_msg else ""
        super().__init__(f"{prefix}Error validating [{name}={value!r}]. {details}")


def _function_name(function: Callable) -> str:
    return getattr(function, '__name__', repr(function))


def _normalize_custom(custom: CustomChecks) -> list[tuple[CustomCheck, str | None]]:
    def is_check_with_message(item):
        return isinstance(item, tuple) and len(item) == 2 and callable(item[0]) and isinstance(item[1], str)

    if callable(custom):
        return [(custom, None)]
    if is_check_with_message(custom):
        return [cast(tuple[CustomCheck, str], custom)]
    if isinstance(custom, (str, bytes)) or not isinstance(custom, Iterable):
        raise TypeError(f"custom must be a callable or a list of callables, not {type(custom).__name__}")
    result = []
    for item in custom:
        if callable(item):
            result.append((item, None))
        elif is_check_with_message(item):
            result.append(item)
        else:
            raise TypeError(f"custom checks must be callables or (callable, help_msg) tuples, not {item!r}")
    return result


def _is_subclass(value: Any, classes: type | tuple[type, ...]) -> bool:
    return isinstance(value, type) and issubclass(value, classes)


def _builtin_checks_failure(value: Any, *, equals, instance_of, subclass_of, is_in, contains, subset_of, superset_of,
                            min_value, min_strict, max_value, max_strict, empty, length, min_len,
                            max_len) -> str | None:
    """Return a description of the first failed check, or None if all pass."""
    if equals is not None and value != equals:
        return f"x == {equals!r} does not hold for x={value!r}."
    if instance_of is not None and not isinstance(value, instance_of):
        return f"Value should be an instance of {instance_of!r}, found {type(value)!r}."
    if subclass_of is not None and not _is_subclass(value, subclass_of):
        return f"Value should be a subclass of {subclass_of!r}."
    if is_in is not None and value not in is_in:
        return f"x in {is_in!r} does not hold for x={value!r}."
    if contains is not None and contains not in value:
        return f"{contains!r} in x does not hold for x={value!r}."
    if subset_of is not None and value - subset_of:
        return f"x should be a subset of {subset_of!r}; unsupported: {value - subset_of!r}."
    if superset_of is not None and superset_of - value:
        return f"x should be a superset of {superset_of!r}; missing: {superset_of - value!r}."
    if min_value is not None and not (value > min_value if min_strict else value >= min_value):
        return f"x {'>' if min_strict else '>='} {min_value!r} does not hold for x={value!r}."
    if max_value is not None and not (value < max_value if max_strict else value <= max_value):
        return f"x {'<' if max_strict else '<='} {max_value!r} does not hold for x={value!r}."
    if empty is True and len(value) > 0:
        return f"len(x) == 0 does not hold for x={value!r}."
    if empty is False and len(value) == 0:
        return "len(x) > 0 does not hold for x=<empty>."
    if length is not None and len(value) != length:
        return f"len(x) == {length} does not hold for x={value!r}."
    if min_len is not None and len(value) < min_len:
        return f"len(x) >= {min_len} does not hold for x={value!r}."
    if max_len is not None and len(value) > max_len:
        return f"len(x) <= {max_len} does not hold for x={value!r}."
    return None


def validate(
        name: str,
        value: Any,
        enforce_not_none: bool = True,
        equals: Any = None,
        instance_of: type | tuple[type, ...] | None = None,
        subclass_of: type | tuple[type, ...] | None = None,
        is_in: Any = None,
        subset_of: Any = None,
        contains: Any = None,
        superset_of: Any = None,
        min_value: Any = None,
        min_strict: bool = False,
        max_value: Any = None,
        max_strict: bool = False,
        length: int | None = None,
        empty: bool | None = None,
        min_len: int | None = None,
        max_len: int | None = None,
        custom: CustomChecks | None = None,
        error_type: type[ValidationError] | None = None,
        help_msg: str | None = None,
        **kw_context_args: Any,
) -> None:
    """Validate `value` and raise `ValidationError` (a `ValueError`) with a descriptive message if it is invalid.

    Checks are skipped when their argument is None. `None` itself is rejected unless `enforce_not_none=False`,
    in which case it skips the built-in checks but is still passed to `custom`.

    `custom` is a callable, a `(callable, help_msg)` tuple, or a list of them. A custom check passes if it returns
    True or None, and fails if it returns anything else or raises.

    `help_msg` is prepended to the error message, after formatting it with `kw_context_args` and with
    `var_name`/`var_value` (the name and value being validated).
    """
    if kw_context_args and help_msg is None and error_type is None:
        raise ValueError(f"Keyword context arguments have been provided but `help_msg` and `error_type` "
                         f"have not: {kw_context_args}")
    if error_type is not None and not (isinstance(error_type, type) and issubclass(error_type, ValidationError)):
        raise TypeError(f"error_type must be a subclass of ValidationError, not {error_type!r}")
    error_class = error_type or ValidationError

    def fail(details: str, message: str | None = help_msg, cause: BaseException | None = None) -> NoReturn:
        if message is not None:
            try:
                message = message.format(var_name=name, var_value=value, **kw_context_args)
            except (KeyError, IndexError, ValueError, AttributeError):
                pass  # keep the template as is rather than hiding the validation error
        raise error_class(name, value, details, message, kw_context_args) from cause

    if value is None:
        if enforce_not_none:
            fail("The value must be non-None.")
    else:
        try:
            details = _builtin_checks_failure(
                value, equals=equals, instance_of=instance_of, subclass_of=subclass_of, is_in=is_in,
                contains=contains, subset_of=subset_of, superset_of=superset_of, min_value=min_value,
                min_strict=min_strict, max_value=max_value, max_strict=max_strict, empty=empty, length=length,
                min_len=min_len, max_len=max_len)
        except Exception as e:  # noqa: BLE001 - any failure of a check is reported as ValidationError
            fail(f"Validation raised {type(e).__name__}: {e}", cause=e)
        else:
            if details is not None:
                fail(details)

    if custom is not None:
        for check, check_help_msg in _normalize_custom(custom):
            message = check_help_msg if check_help_msg is not None else help_msg
            try:
                result = check(value)
            except Exception as e:  # noqa: BLE001 - any failure of a custom check is reported as ValidationError
                fail(f"Function [{_function_name(check)}] raised {type(e).__name__}: {e}", message, cause=e)
            if result is not True and result is not None:
                fail(f"Function [{_function_name(check)}] returned [{result!r}] for value {value!r}.", message)


@typeguard.typechecked
def pattern(regex: str) -> Callable[[object], bool]:
    if regex == '.*':
        def res(value):
            return isinstance(value, str)
    else:
        r = re.compile(regex)

        def res(value):
            return isinstance(value, str) and bool(r.fullmatch(value))

    res.__name__ = f'pattern({regex})'
    return res


@typeguard.typechecked
def validate_does_not_have_attributes(cls, attributes: list[str], and_annotations: bool = False):
    if and_annotations:
        validate(
            f"{cls.__name__} has no attribute __annotations__",
            hasattr(cls, '__annotations__') and cls.__annotations__ != {},
            equals=False
        )
    for attribute in attributes:
        validate(f"{cls.__name__} has no attribute {attribute}", hasattr(cls, attribute), equals=False)
