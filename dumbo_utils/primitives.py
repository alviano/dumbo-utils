import dataclasses
import functools
import operator
from dataclasses import InitVar
from typing import Optional, Union

import typeguard

from dumbo_utils import validation
from dumbo_utils.validation import validate, validate_does_not_have_attributes


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_str(value) -> bool:
    return isinstance(value, str)


def _validate_type(value, type_check) -> None:
    # enforce_not_none=False makes None fail the check with ValueError, like any other wrong type
    validate('value', value, custom=type_check, enforce_not_none=False)


def _arithmetic(cls):
    for attribute in ('__add__', '__radd__', '__sub__', '__rsub__', '__mul__', '__rmul__', '__neg__'):
        validate(cls.__name__, hasattr(cls, attribute), equals=False)

    def operand(other):
        if type(other) is cls:
            return other.value
        if _is_int(other):
            return other
        return NotImplemented

    def binary(op, reflected=False):
        def method(self, other):
            other_value = operand(other)
            if other_value is NotImplemented:
                return NotImplemented
            return cls(op(other_value, self.value) if reflected else op(self.value, other_value))
        return method

    setattr(cls, '__add__', binary(operator.add))
    setattr(cls, '__radd__', binary(operator.add, reflected=True))
    setattr(cls, '__sub__', binary(operator.sub))
    setattr(cls, '__rsub__', binary(operator.sub, reflected=True))
    setattr(cls, '__mul__', binary(operator.mul))
    setattr(cls, '__rmul__', binary(operator.mul, reflected=True))
    setattr(cls, '__neg__', lambda self: self * -1)


@typeguard.typechecked
def bounded_integer(min_value: int, max_value: int):
    validate('min_value', min_value, max_value=max_value)

    def decorator(cls):
        validate_does_not_have_attributes(cls, [
            '__int__',
            'min_value',
            'max_value',
            'parse',
            'of',
            'toJSON',
        ], and_annotations=True)

        cls.__annotations__ = {'value': int}

        if getattr(cls, '__str__') == getattr(object, '__str__'):
            setattr(cls, '__str__', lambda self: str(self.value))
        if getattr(cls, '__format__') == getattr(object, '__format__'):
            setattr(cls, '__format__', lambda self, format_spec: self.value.__format__(format_spec))

        def of(value):
            # strings are parsed; anything else must already be an int (no silent truncation of floats)
            return cls(int(value) if isinstance(value, str) else value)

        setattr(cls, '__int__', lambda self: self.value)
        setattr(cls, 'min_value', staticmethod(lambda: min_value))
        setattr(cls, 'max_value', staticmethod(lambda: max_value))
        setattr(cls, 'parse', staticmethod(of))
        setattr(cls, 'of', staticmethod(of))

        def validate_value(self):
            _validate_type(self.value, _is_int)
            validate('value', self.value, min_value=self.min_value(), max_value=self.max_value())

        if hasattr(cls, '__post_init__'):
            fun = getattr(cls, '__post_init__')

            def post_init(self):
                validate_value(self)
                fun(self)
        else:
            post_init = validate_value

        setattr(cls, '__post_init__', post_init)
        setattr(cls, 'toJSON', lambda self: self.value)

        _arithmetic(cls)

        return dataclasses.dataclass(frozen=True, order=True)(cls)

    return decorator


@typeguard.typechecked
def bounded_string(min_length: int, max_length: int, pattern: str = r'.*'):
    validate('min_length', min_length, min_value=0, max_value=max_length)
    validate('max_length', max_length, min_value=min_length)

    def decorator(cls):
        validate_does_not_have_attributes(cls, [
            'min_length',
            'max_length',
            'pattern',
            'parse',
            'of',
            'toJSON',
            '__len__',
            'length',
        ], and_annotations=True)

        cls.__annotations__ = {'value': str}

        if getattr(cls, '__str__') == getattr(object, '__str__'):
            setattr(cls, '__str__', lambda self: self.value)

        setattr(cls, 'min_length', staticmethod(lambda: min_length))
        setattr(cls, 'max_length', staticmethod(lambda: max_length))
        setattr(cls, 'pattern', staticmethod(lambda: pattern))
        setattr(cls, 'parse', staticmethod(lambda s: cls(s)))
        setattr(cls, 'of', staticmethod(lambda s: cls(s)))
        setattr(cls, 'toJSON', lambda self: self.value)
        setattr(cls, '__len__', lambda self: len(self.value))
        setattr(cls, 'length', property(lambda self: len(self.value)))

        def validate_value(self):
            _validate_type(self.value, _is_str)
            validate('value', self.value, min_len=self.min_length(), max_len=self.max_length(),
                     custom=validation.pattern(pattern))

        if hasattr(cls, '__post_init__'):
            fun = getattr(cls, '__post_init__')

            def post_init(self):
                validate_value(self)
                fun(self)
        else:
            post_init = validate_value
        setattr(cls, '__post_init__', post_init)

        return dataclasses.dataclass(frozen=True, order=True)(cls)

    return decorator


@dataclasses.dataclass(frozen=True)
class PrivateKey:
    default_name: str = dataclasses.field(default="key")
    default_help_msg: str = dataclasses.field(default="Invalid call to private method")

    def validate(self, key: "PrivateKey", name: Optional[str] = None, help_msg: Optional[str] = None):
        # identity, not equality: a fresh PrivateKey() compares equal to this one
        def is_private_key(value):
            return value is self

        validate(name if name is not None else self.default_name, key, custom=is_private_key,
                 enforce_not_none=False,
                 help_msg=help_msg if help_msg is not None else self.default_help_msg)


@typeguard.typechecked
@functools.total_ordering
@dataclasses.dataclass(frozen=True)
class PositiveIntegerOrUnbounded:
    __value: Optional[int]

    key: InitVar[PrivateKey]
    __key = PrivateKey()

    def __post_init__(self, key: object):  # checked by PrivateKey, so forged keys raise ValueError
        self.__key.validate(key)

    @staticmethod
    def of(value: int) -> "PositiveIntegerOrUnbounded":
        validate("value", value, custom=_is_int)
        validate("value", value, min_value=1)
        res = PositiveIntegerOrUnbounded(value, key=PositiveIntegerOrUnbounded.__key)
        return res

    @staticmethod
    def of_unbounded() -> "PositiveIntegerOrUnbounded":
        return PositiveIntegerOrUnbounded(None, key=PositiveIntegerOrUnbounded.__key)

    @property
    def int_value(self) -> int:
        validate("value", self.is_int, equals=True)
        return self.__value

    @property
    def is_int(self) -> bool:
        return self.__value is not None

    @property
    def is_unbounded(self) -> bool:
        return self.__value is None

    def __str__(self):
        return f"{self.__value}" if self.is_int else "unbounded"

    def __lt__(self, other: "PositiveIntegerOrUnbounded") -> bool:
        if self.is_unbounded:
            return False
        if other.is_unbounded:
            return True
        return self.__value < other.__value

    def greater_than(self, value: int) -> bool:
        return self.is_unbounded or self.__value > value

    def __add__(self, other: Union[int, "PositiveIntegerOrUnbounded"]) -> "PositiveIntegerOrUnbounded":
        if self.is_unbounded or (type(other) is PositiveIntegerOrUnbounded and other.is_unbounded):
            return PositiveIntegerOrUnbounded.of_unbounded()
        other_value = other.__value if type(other) is PositiveIntegerOrUnbounded else other
        validate("other", other_value, custom=_is_int)
        return PositiveIntegerOrUnbounded.of(self.__value + other_value)
