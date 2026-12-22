import dataclasses
import functools
import operator
import types
from collections.abc import Callable
from dataclasses import InitVar
from typing import Any, ClassVar, Self, Union

import typeguard

from dumbo_utils import validation
from dumbo_utils.validation import ValidationError, validate, validate_does_not_have_attributes


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_str(value) -> bool:
    return isinstance(value, str)


def _validate_type(value, type_check) -> None:
    # enforce_not_none=False makes None fail the check with ValueError, like any other wrong type
    validate('value', value, custom=type_check, enforce_not_none=False)


def _frozen_setattr(self, name: str, value: Any) -> None:
    raise dataclasses.FrozenInstanceError(f"cannot assign to field {name!r}")


def _frozen_delattr(self, name: str) -> None:
    raise dataclasses.FrozenInstanceError(f"cannot delete field {name!r}")


def _chain_post_init(cls: type) -> None:
    """Make a __post_init__ defined in `cls` run after the inherited checks, so subclasses only add checks."""
    own_post_init = cls.__dict__.get('__post_init__')
    if own_post_init is None:
        return
    inherited_post_init = next(klass.__dict__['__post_init__'] for klass in cls.__mro__[1:]
                               if '__post_init__' in klass.__dict__)

    @functools.wraps(own_post_init)
    def post_init(self):
        inherited_post_init(self)
        own_post_init(self)

    cls.__post_init__ = post_init


def _require_subclass(cls: type, root: type) -> None:
    if cls is root:
        raise TypeError(f"{root.__name__} cannot be instantiated directly: subclass it, "
                        f"e.g. class Percentage({root.__name__}, ...)")


@dataclasses.dataclass(frozen=True, order=True)
class BoundedInteger:
    """An immutable int between bounds, set when subclassing:

        class Percentage(BoundedInteger, min_value=0, max_value=100):
            pass

    A subclass may omit the bounds to inherit them. A `__post_init__` defined in a subclass runs after the
    inherited checks (no need to call `super().__post_init__()`). Invalid values raise `ValueError`;
    arithmetic accepts ints and instances of the same class, and raises `TypeError` for other operands.
    """
    value: int

    _min_value: ClassVar[int]
    _max_value: ClassVar[int]

    def __init_subclass__(cls, *, min_value: int | None = None, max_value: int | None = None) -> None:
        super().__init_subclass__()
        if min_value is None:
            min_value = getattr(cls, '_min_value', None)
        if max_value is None:
            max_value = getattr(cls, '_max_value', None)
        if min_value is None or max_value is None:
            raise TypeError(f"{cls.__name__} needs bounds: class {cls.__name__}(BoundedInteger, "
                            f"min_value=..., max_value=...)")
        validate('min_value', min_value, custom=_is_int)
        validate('max_value', max_value, custom=_is_int)
        validate('min_value', min_value, max_value=max_value)
        cls._min_value = min_value
        cls._max_value = max_value
        _chain_post_init(cls)

    def __new__(cls, *args: Any, **kwargs: Any) -> Self:
        _require_subclass(cls, BoundedInteger)
        return super().__new__(cls)

    def __post_init__(self) -> None:
        value = self.value
        # fast path for valid values; the same checks through validate() build the error otherwise
        if _is_int(value) and self._min_value <= value <= self._max_value:
            return
        _validate_type(value, _is_int)
        validate('value', value, min_value=self._min_value, max_value=self._max_value)

    @classmethod
    def min_value(cls) -> int:
        return cls._min_value

    @classmethod
    def max_value(cls) -> int:
        return cls._max_value

    @classmethod
    def parse(cls, value: str | int) -> Self:
        """Build an instance from an int, or from a string holding an int (floats are rejected, not truncated)."""
        return cls(int(value) if isinstance(value, str) else value)

    of = parse

    def toJSON(self) -> int:
        return self.value

    def __int__(self) -> int:
        return self.value

    def __str__(self) -> str:
        return str(self.value)

    def __format__(self, format_spec: str) -> str:
        return format(self.value, format_spec)

    def _operand(self, other: object) -> int | None:
        if type(other) is type(self):
            return other.value
        return other if _is_int(other) else None  # type: ignore[return-value]

    def _binary(self, op: Callable[[int, int], int], other: object, reflected: bool = False) -> Any:
        other_value = self._operand(other)
        if other_value is None:
            return NotImplemented
        return type(self)(op(other_value, self.value) if reflected else op(self.value, other_value))

    def __add__(self, other: Self | int) -> Self:
        return self._binary(operator.add, other)

    def __radd__(self, other: int) -> Self:
        return self._binary(operator.add, other, reflected=True)

    def __sub__(self, other: Self | int) -> Self:
        return self._binary(operator.sub, other)

    def __rsub__(self, other: int) -> Self:
        return self._binary(operator.sub, other, reflected=True)

    def __mul__(self, other: Self | int) -> Self:
        return self._binary(operator.mul, other)

    def __rmul__(self, other: int) -> Self:
        return self._binary(operator.mul, other, reflected=True)

    def __neg__(self) -> Self:
        return self * -1


@dataclasses.dataclass(frozen=True, order=True)
class BoundedString:
    """An immutable str with length bounds and an optional regex (matching the whole string), set when subclassing:

        class Identifier(BoundedString, min_length=1, max_length=32, pattern=r"[a-z_][a-z0-9_]*"):
            pass

    A subclass may omit the bounds and the pattern to inherit them. A `__post_init__` defined in a subclass runs
    after the inherited checks. Invalid values raise `ValueError`.
    """
    value: str

    _min_length: ClassVar[int]
    _max_length: ClassVar[int]
    _pattern: ClassVar[str]
    _pattern_check: ClassVar[Callable[[object], bool]]

    def __init_subclass__(cls, *, min_length: int | None = None, max_length: int | None = None,
                          pattern: str | None = None) -> None:
        super().__init_subclass__()
        if min_length is None:
            min_length = getattr(cls, '_min_length', None)
        if max_length is None:
            max_length = getattr(cls, '_max_length', None)
        the_pattern: str = pattern if pattern is not None else getattr(cls, '_pattern', r'.*')
        if min_length is None or max_length is None:
            raise TypeError(f"{cls.__name__} needs bounds: class {cls.__name__}(BoundedString, "
                            f"min_length=..., max_length=...)")
        validate('min_length', min_length, custom=_is_int)
        validate('max_length', max_length, custom=_is_int)
        validate('min_length', min_length, min_value=0, max_value=max_length)
        validate('pattern', the_pattern, custom=_is_str)
        cls._min_length = min_length
        cls._max_length = max_length
        cls._pattern = the_pattern
        cls._pattern_check = staticmethod(validation.pattern(the_pattern))
        _chain_post_init(cls)

    def __new__(cls, *args: Any, **kwargs: Any) -> Self:
        _require_subclass(cls, BoundedString)
        return super().__new__(cls)

    def __post_init__(self) -> None:
        value = self.value
        # fast path for valid values; the same checks through validate() build the error otherwise
        if isinstance(value, str) and self._min_length <= len(value) <= self._max_length and self._pattern_check(value):
            return
        _validate_type(value, _is_str)
        validate('value', value, min_len=self._min_length, max_len=self._max_length, custom=self._pattern_check)

    @classmethod
    def min_length(cls) -> int:
        return cls._min_length

    @classmethod
    def max_length(cls) -> int:
        return cls._max_length

    @classmethod
    def pattern(cls) -> str:
        return cls._pattern

    @classmethod
    def parse(cls, value: str) -> Self:
        return cls(value)

    of = parse

    def toJSON(self) -> str:
        return self.value

    def __str__(self) -> str:
        return self.value

    def __len__(self) -> int:
        return len(self.value)

    @property
    def length(self) -> int:
        return len(self.value)


for _cls in (BoundedInteger, BoundedString):
    # dataclass(frozen=True) only blocks fields on subclasses; block every attribute, as the decorators did
    _cls.__setattr__ = _frozen_setattr
    _cls.__delattr__ = _frozen_delattr


def _subclass_from_decorated(cls: type, base: type, reserved: list[str], **class_kwargs: Any) -> Any:
    validate_does_not_have_attributes(cls, reserved, and_annotations=True)
    namespace = {key: value for key, value in cls.__dict__.items()
                 if key not in ('__dict__', '__weakref__') and not key.startswith('__annotat')}
    bases = tuple(klass for klass in cls.__bases__ if klass is not object)
    return types.new_class(cls.__name__, (base, *bases), class_kwargs, lambda ns: ns.update(namespace))


@typeguard.typechecked
def bounded_integer(min_value: int, max_value: int):
    """Decorator form of `BoundedInteger`, kept for compatibility. Prefer subclassing, which type checkers
    understand: `class Percentage(BoundedInteger, min_value=0, max_value=100)`."""
    validate('min_value', min_value, max_value=max_value)

    def decorator(cls):
        return _subclass_from_decorated(cls, BoundedInteger, [
            '__int__', 'min_value', 'max_value', 'parse', 'of', 'toJSON',
            '__add__', '__radd__', '__sub__', '__rsub__', '__mul__', '__rmul__', '__neg__',
        ], min_value=min_value, max_value=max_value)

    return decorator


@typeguard.typechecked
def bounded_string(min_length: int, max_length: int, pattern: str = r'.*'):
    """Decorator form of `BoundedString`, kept for compatibility. Prefer subclassing, which type checkers
    understand: `class Identifier(BoundedString, min_length=1, max_length=32)`."""
    validate('min_length', min_length, min_value=0, max_value=max_length)
    validate('max_length', max_length, min_value=min_length)

    def decorator(cls):
        return _subclass_from_decorated(cls, BoundedString, [
            'min_length', 'max_length', 'pattern', 'parse', 'of', 'toJSON', '__len__', 'length',
        ], min_length=min_length, max_length=max_length, pattern=pattern)

    return decorator


@dataclasses.dataclass(frozen=True)
class PrivateKey:
    default_name: str = dataclasses.field(default="key")
    default_help_msg: str = dataclasses.field(default="Invalid call to private method")

    def validate(self, key: object, name: str | None = None, help_msg: str | None = None):
        if key is self:  # fast path for the right key
            return

        # identity, not equality: a fresh PrivateKey() compares equal to this one
        def is_private_key(value):
            return value is self

        validate(name if name is not None else self.default_name, key, custom=is_private_key,
                 enforce_not_none=False,
                 help_msg=help_msg if help_msg is not None else self.default_help_msg)


def _type_name(value: object) -> str:
    if value is None:
        return "None"
    cls = type(value)
    return cls.__qualname__ if cls.__module__ == "builtins" else f"{cls.__module__}.{cls.__qualname__}"


def _check_argument(name: str, value: object, expected: type) -> None:
    """Raise typeguard's TypeCheckError, with its message, if `value` is not an instance of `expected`."""
    if not isinstance(value, expected):
        expected_name = expected.__qualname__ if expected.__module__ == "builtins" \
            else f"{expected.__module__}.{expected.__qualname__}"
        raise typeguard.TypeCheckError(f'argument "{name}" ({_type_name(value)}) is not an instance of {expected_name}')


# Not @typeguard.typechecked, which made every call several times slower: the methods check their arguments
# explicitly and raise typeguard.TypeCheckError like typeguard did.
@functools.total_ordering
@dataclasses.dataclass(frozen=True)
class PositiveIntegerOrUnbounded:
    _value: int | None

    key: InitVar[PrivateKey]
    __key = PrivateKey()

    def __post_init__(self, key: object):  # checked by PrivateKey, so forged keys raise ValueError
        self.__key.validate(key)

    @staticmethod
    def of(value: int) -> "PositiveIntegerOrUnbounded":
        _check_argument("value", value, int)
        if not (_is_int(value) and value >= 1):  # bool is an int for typeguard, but not a valid value
            validate("value", value, custom=_is_int)
            validate("value", value, min_value=1)
        return PositiveIntegerOrUnbounded(value, key=PositiveIntegerOrUnbounded.__key)

    @staticmethod
    def of_unbounded() -> "PositiveIntegerOrUnbounded":
        return PositiveIntegerOrUnbounded(None, key=PositiveIntegerOrUnbounded.__key)

    @property
    def int_value(self) -> int:
        if self._value is None:
            raise ValidationError("value", self, "The value is unbounded.")
        return self._value

    @property
    def is_int(self) -> bool:
        return self._value is not None

    @property
    def is_unbounded(self) -> bool:
        return self._value is None

    def __str__(self):
        return f"{self._value}" if self._value is not None else "unbounded"

    def __repr__(self):
        if self._value is None:
            return "PositiveIntegerOrUnbounded.of_unbounded()"
        return f"PositiveIntegerOrUnbounded.of({self._value})"

    def __lt__(self, other: "PositiveIntegerOrUnbounded") -> bool:
        _check_argument("other", other, PositiveIntegerOrUnbounded)
        if self._value is None:
            return False
        if other._value is None:
            return True
        return self._value < other._value

    def greater_than(self, value: int) -> bool:
        _check_argument("value", value, int)
        return self._value is None or self._value > value

    def __add__(self, other: Union[int, "PositiveIntegerOrUnbounded"]) -> "PositiveIntegerOrUnbounded":
        if not isinstance(other, (int, PositiveIntegerOrUnbounded)):
            raise typeguard.TypeCheckError(
                f'argument "other" ({_type_name(other)}) did not match any element in the union:\n'
                f'  int: is not an instance of int\n'
                f'  dumbo_utils.primitives.PositiveIntegerOrUnbounded: is not an instance of '
                f'dumbo_utils.primitives.PositiveIntegerOrUnbounded')
        if isinstance(other, PositiveIntegerOrUnbounded):
            if other._value is None:
                return PositiveIntegerOrUnbounded.of_unbounded()
            other_value = other._value
        else:
            other_value = other
        if self._value is None:
            return PositiveIntegerOrUnbounded.of_unbounded()
        if not _is_int(other_value):
            validate("other", other_value, custom=_is_int)
        return PositiveIntegerOrUnbounded.of(self._value + other_value)
