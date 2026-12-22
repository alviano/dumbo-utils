import dataclasses
from dataclasses import InitVar
from typing import Any, ClassVar

import pytest

from dumbo_utils.primitives import PositiveIntegerOrUnbounded, PrivateKey, bounded_integer, bounded_string
from dumbo_utils.validation import validate


@pytest.mark.parametrize("min_value", list(range(10)))
def test_bounded_integer_min_value(min_value):
    @bounded_integer(min_value=min_value, max_value=min_value + 10)
    class Foo:
        ...

    assert Foo(min_value).value == Foo.min_value()
    with pytest.raises(ValueError):
        Foo(min_value - 1)


@pytest.mark.parametrize("max_value", list(range(10)))
def test_bounded_integer_max_value(max_value):
    @bounded_integer(min_value=0, max_value=max_value)
    class Foo:
        ...

    assert Foo(max_value).value == Foo.max_value()
    with pytest.raises(ValueError):
        Foo(max_value + 1)


def test_bounded_integer_with_post_init():
    @bounded_integer(min_value=10, max_value=20)
    class Even:
        def __post_init__(self):
            validate("value", self.value, custom=lambda value: value % 2 == 0)

    assert Even(10).value == 10

    with pytest.raises(ValueError):
        Even(11)


@pytest.mark.parametrize("min_length", list(range(10)))
def test_bounded_string_min_length(min_length):
    @bounded_string(min_length=min_length, max_length=min_length + 10)
    class Foo:
        ...

    # assert len(Foo("A" * min_length)) == Foo.min_length()
    assert Foo("A" * min_length).length == Foo.min_length()
    if min_length > 0:
        with pytest.raises(ValueError):
            Foo("A" * (min_length - 1))


@pytest.mark.parametrize("max_length", list(range(10)))
def test_bounded_string_max_length(max_length):
    @bounded_string(min_length=0, max_length=max_length)
    class Foo:
        ...

    assert Foo("A" * max_length).length == Foo.max_length()
    with pytest.raises(ValueError):
        Foo("A" * (max_length + 1))


def test_bounded_string_pattern():
    @bounded_string(min_length=0, max_length=10, pattern=r"[A-Z]*")
    class Foo:
        ...

    assert Foo("A" * 5).length == 5
    with pytest.raises(ValueError):
        Foo("a" * 5)


def test_bounded_string_with_post_init():
    @bounded_string(min_length=2, max_length=2)
    class Foo:
        def __post_init__(self):
            validate("value", self.value[0] != self.value[1], equals=True)

    assert Foo("AB").value == "AB"
    with pytest.raises(ValueError):
        Foo("AA")


def test_private_key():
    @dataclasses.dataclass
    class Foo:
        key: InitVar[Any]
        __key: ClassVar[PrivateKey] = PrivateKey()  # ClassVar: not a field, so __init__ cannot receive it

        def __post_init__(self, key: Any):
            self.__key.validate(key)

        @staticmethod
        def of():
            return Foo(Foo.__key)

    Foo.of()
    with pytest.raises(ValueError):
        Foo(object())
    forged = PrivateKey()
    with pytest.raises(TypeError, match="unexpected keyword argument"):
        Foo(forged, _Foo__key=forged)  # type: ignore[call-arg]


@pytest.mark.parametrize("forged_key", [None, object(), PrivateKey()])
def test_private_key_rejects_forged_keys(forged_key):
    key = PrivateKey()
    with pytest.raises(ValueError):
        key.validate(forged_key)


def test_private_key_custom_name_and_help_msg():
    key = PrivateKey()
    with pytest.raises(ValueError, match="use the factory"):
        key.validate(None, name="token", help_msg="use the factory")


def test_positive_integer_or_unbounded_rejects_forged_keys():
    with pytest.raises(ValueError):
        PositiveIntegerOrUnbounded(1, key=None)
    with pytest.raises(ValueError):
        PositiveIntegerOrUnbounded(1, key=PrivateKey())


def test_positive_integer_or_unbounded():
    assert PositiveIntegerOrUnbounded.of(1).int_value == 1
    assert PositiveIntegerOrUnbounded.of_unbounded().is_unbounded
    with pytest.raises(ValueError):
        _ = PositiveIntegerOrUnbounded.of_unbounded().int_value
    with pytest.raises(ValueError):
        PositiveIntegerOrUnbounded.of(0)


def test_positive_integer_or_unbounded_order():
    assert PositiveIntegerOrUnbounded.of(1) < PositiveIntegerOrUnbounded.of(2)
    assert PositiveIntegerOrUnbounded.of(1) < PositiveIntegerOrUnbounded.of_unbounded()


def test_positive_integer_or_unbounded_addition():
    assert PositiveIntegerOrUnbounded.of(1) + PositiveIntegerOrUnbounded.of(1) == PositiveIntegerOrUnbounded.of(2)
    assert PositiveIntegerOrUnbounded.of(1) + PositiveIntegerOrUnbounded.of_unbounded() == \
           PositiveIntegerOrUnbounded.of_unbounded()
    assert PositiveIntegerOrUnbounded.of(1) + 0 == PositiveIntegerOrUnbounded.of(1)
    with pytest.raises(ValueError):
        PositiveIntegerOrUnbounded.of(1) + (-1)


def test_bounded_integer_arithmetic():
    @bounded_integer(min_value=-10, max_value=10)
    class Foo:
        ...

    assert Foo(2) + Foo(3) == Foo(5)
    assert Foo(2) + 3 == Foo(5)
    assert Foo(2) * 3 == Foo(6)
    assert 3 * Foo(2) == Foo(6)
    assert -Foo(2) == Foo(-2)
    with pytest.raises(ValueError):
        Foo(10) + 1


def test_bounded_integer_reflected_addition_and_subtraction():
    @bounded_integer(min_value=-10, max_value=10)
    class Foo:
        ...

    assert 3 + Foo(2) == Foo(5)
    assert Foo(5) - Foo(2) == Foo(3)
    assert Foo(5) - 2 == Foo(3)
    assert 2 - Foo(5) == Foo(-3)
    with pytest.raises(ValueError):
        Foo(-10) - 1
    with pytest.raises(ValueError):
        10 + Foo(1)


def test_bounded_integer_neg_out_of_bounds():
    @bounded_integer(min_value=0, max_value=10)
    class Foo:
        ...

    assert -Foo(0) == Foo(0)
    with pytest.raises(ValueError):
        -Foo(1)


@bounded_integer(min_value=0, max_value=100)
class Percentage:
    ...


@bounded_integer(min_value=0, max_value=100)
class OtherPercentage:
    ...


@bounded_string(min_length=0, max_length=10)
class ShortName:
    ...


@bounded_string(min_length=0, max_length=10, pattern=r"[a-z]*")
class LowerName:
    ...


@pytest.mark.parametrize("value", [5.5, 5.0, "5", True, None, [5]])
def test_bounded_integer_rejects_non_int_values(value):
    with pytest.raises(ValueError):
        Percentage(value)


@pytest.mark.parametrize("value", [123, None, b"abc", ["a"]])
def test_bounded_string_rejects_non_str_values(value):
    with pytest.raises(ValueError):
        ShortName(value)
    with pytest.raises(ValueError):
        LowerName(value)


def test_bounded_integer_accepts_int_subclasses_other_than_bool():
    class MyInt(int):
        ...

    assert Percentage(MyInt(5)).value == 5


@pytest.mark.parametrize("operation", [
    lambda: Percentage(10) * 0.5,
    lambda: 0.5 * Percentage(10),
    lambda: Percentage(10) + 1.0,
    lambda: Percentage(1) + OtherPercentage(1),
    lambda: OtherPercentage(1) - Percentage(1),
    lambda: Percentage(1) + "a",
    lambda: Percentage(1) + True,
])
def test_bounded_integer_unsupported_operands(operation):
    with pytest.raises(TypeError, match="unsupported operand"):
        operation()


def test_bounded_integer_of_and_parse():
    assert Percentage.of(7) == Percentage(7)
    assert Percentage.of("7") == Percentage(7)
    assert Percentage.parse("7") == Percentage(7)
    for value in [2.7, 2.0, True]:
        with pytest.raises(ValueError):
            Percentage.of(value)
    with pytest.raises(ValueError):
        Percentage.parse("2.7")


def test_bounded_integer_keeps_user_format():
    @bounded_integer(min_value=0, max_value=10)
    class Foo:
        def __format__(self, format_spec):
            return "custom"

    assert f"{Foo(1)}" == "custom"
    assert f"{Percentage(7):03d}" == "007"


def test_bounded_string_rejects_user_length():
    with pytest.raises(ValueError):
        @bounded_string(min_length=0, max_length=10)
        class Foo:
            length = "mine"


def test_positive_integer_or_unbounded_rejects_bool():
    with pytest.raises(ValueError):
        PositiveIntegerOrUnbounded.of(True)
    with pytest.raises(ValueError):
        PositiveIntegerOrUnbounded.of(1) + True


def test_positive_integer_or_unbounded_str_and_repr():
    assert str(PositiveIntegerOrUnbounded.of(3)) == "3"
    assert str(PositiveIntegerOrUnbounded.of_unbounded()) == "unbounded"
    assert repr(PositiveIntegerOrUnbounded.of(3)) == "PositiveIntegerOrUnbounded.of(3)"
    assert repr(PositiveIntegerOrUnbounded.of_unbounded()) == "PositiveIntegerOrUnbounded.of_unbounded()"


def test_positive_integer_or_unbounded_is_int():
    assert PositiveIntegerOrUnbounded.of(3).is_int and not PositiveIntegerOrUnbounded.of(3).is_unbounded
    assert not PositiveIntegerOrUnbounded.of_unbounded().is_int


def test_positive_integer_or_unbounded_greater_than():
    assert PositiveIntegerOrUnbounded.of(3).greater_than(2)
    assert not PositiveIntegerOrUnbounded.of(3).greater_than(3)
    assert PositiveIntegerOrUnbounded.of_unbounded().greater_than(10**100)


def test_positive_integer_or_unbounded_int_value_of_unbounded():
    with pytest.raises(ValueError, match="unbounded"):
        _ = PositiveIntegerOrUnbounded.of_unbounded().int_value


def test_positive_integer_or_unbounded_unbounded_addition():
    unbounded = PositiveIntegerOrUnbounded.of_unbounded()
    assert unbounded + 1 == unbounded
    assert unbounded + PositiveIntegerOrUnbounded.of(1) == unbounded
    assert unbounded + unbounded == unbounded
    assert sorted([unbounded, PositiveIntegerOrUnbounded.of(2), PositiveIntegerOrUnbounded.of(1)]) == \
        [PositiveIntegerOrUnbounded.of(1), PositiveIntegerOrUnbounded.of(2), unbounded]
    assert PositiveIntegerOrUnbounded.of(2) > PositiveIntegerOrUnbounded.of(1)
    assert not unbounded < PositiveIntegerOrUnbounded.of_unbounded()


@pytest.mark.parametrize("call, message", [
    (lambda: PositiveIntegerOrUnbounded.of(5.0), 'argument "value" (float) is not an instance of int'),
    (lambda: PositiveIntegerOrUnbounded.of(None), 'argument "value" (None) is not an instance of int'),
    (lambda: PositiveIntegerOrUnbounded.of(1) < 5,
     'argument "other" (int) is not an instance of dumbo_utils.primitives.PositiveIntegerOrUnbounded'),
    (lambda: PositiveIntegerOrUnbounded.of(1) >= None,
     'argument "other" (None) is not an instance of dumbo_utils.primitives.PositiveIntegerOrUnbounded'),
    (lambda: PositiveIntegerOrUnbounded.of(1).greater_than("2"), 'argument "value" (str) is not an instance of int'),
    (lambda: PositiveIntegerOrUnbounded.of(1) + 2.5,
     ('argument "other" (float) did not match any element in the union:\n'
     '  int: is not an instance of int\n'
     '  dumbo_utils.primitives.PositiveIntegerOrUnbounded: is not an instance of '
     'dumbo_utils.primitives.PositiveIntegerOrUnbounded')),
    (lambda: PositiveIntegerOrUnbounded.of_unbounded() + "1",
     'argument "other" (str) did not match any element in the union:'),
    (lambda: PositiveIntegerOrUnbounded.of(1) < PrivateKey(),
     ('argument "other" (dumbo_utils.primitives.PrivateKey) is not an instance of '
     'dumbo_utils.primitives.PositiveIntegerOrUnbounded')),
])
def test_positive_integer_or_unbounded_wrong_types_raise_typeguard_error(call, message):
    import typeguard

    with pytest.raises(typeguard.TypeCheckError) as error:
        call()
    assert str(error.value).startswith(message)
