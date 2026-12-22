import copy
import dataclasses
import pickle

import pytest

from dumbo_utils.primitives import BoundedInteger, BoundedString, bounded_integer
from dumbo_utils.validation import validate


class Percentage(BoundedInteger, min_value=0, max_value=100):
    ...


class EvenPercentage(Percentage):
    def __post_init__(self):
        validate("value", self.value % 2, equals=0)


class SmallEvenPercentage(EvenPercentage, max_value=10):
    def __post_init__(self):
        validate("value", self.value, max_value=8)


class OtherPercentage(BoundedInteger, min_value=0, max_value=100):
    ...


class Identifier(BoundedString, min_length=1, max_length=8, pattern=r"[a-z]+"):
    ...


class ShortIdentifier(Identifier, max_length=3):
    ...


@bounded_integer(min_value=0, max_value=100)
class LegacyPercentage:
    def __str__(self):
        return f"{self.value}%"


def test_bounded_integer_class():
    p = Percentage(42)
    assert p.value == 42 and int(p) == 42 and str(p) == "42" and f"{p:03d}" == "042"
    assert repr(p) == "Percentage(value=42)"
    assert Percentage.min_value() == 0 and Percentage.max_value() == 100
    assert Percentage.parse("7") == Percentage.of(7) == Percentage(7)
    assert p.toJSON() == 42
    assert p + 8 == 8 + p == Percentage(50)
    assert p - 2 == Percentage(40) and 50 - p == Percentage(8)
    assert 2 * p == p * 2 == Percentage(84)
    assert -Percentage(0) == Percentage(0)
    assert sorted([Percentage(3), Percentage(1)]) == [Percentage(1), Percentage(3)]
    assert isinstance(p, BoundedInteger)


@pytest.mark.parametrize("value", [-1, 101, 5.5, True, None, "5"])
def test_bounded_integer_class_rejects(value):
    with pytest.raises(ValueError):
        Percentage(value)


def test_bounded_string_class():
    name = Identifier("abc")
    assert name.value == "abc" and str(name) == "abc" and len(name) == name.length == 3
    assert Identifier.min_length() == 1 and Identifier.max_length() == 8 and Identifier.pattern() == "[a-z]+"
    assert Identifier.parse("x") == Identifier.of("x") == Identifier("x")
    assert name.toJSON() == "abc"
    assert isinstance(name, BoundedString)


@pytest.mark.parametrize("value", ["", "abcdefghi", "ABC", "a1", 123, None])
def test_bounded_string_class_rejects(value):
    with pytest.raises(ValueError):
        Identifier(value)


def test_bounds_and_pattern_are_inherited_and_can_be_narrowed():
    assert SmallEvenPercentage.min_value() == 0 and SmallEvenPercentage.max_value() == 10
    assert ShortIdentifier.pattern() == "[a-z]+" and ShortIdentifier.max_length() == 3
    assert ShortIdentifier("ab")
    with pytest.raises(ValueError):
        ShortIdentifier("abcd")
    with pytest.raises(ValueError):
        ShortIdentifier("AB")


def test_post_init_of_each_level_adds_checks():
    assert EvenPercentage(4) and SmallEvenPercentage(8)
    for invalid in [lambda: EvenPercentage(3), lambda: EvenPercentage(102),
                    lambda: SmallEvenPercentage(7), lambda: SmallEvenPercentage(10)]:
        with pytest.raises(ValueError):
            invalid()


def test_different_classes_do_not_mix():
    assert Percentage(2) != OtherPercentage(2)
    assert Percentage(2) != EvenPercentage(2)
    with pytest.raises(TypeError):
        _ = Percentage(2) < EvenPercentage(4)
    with pytest.raises(TypeError, match="unsupported operand"):
        _ = Percentage(1) + OtherPercentage(1)


def test_instances_are_immutable():
    p = Percentage(1)
    with pytest.raises(dataclasses.FrozenInstanceError):
        p.value = 2  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        p.other = 2  # type: ignore[attr-defined]
    with pytest.raises(dataclasses.FrozenInstanceError):
        del p.value


@pytest.mark.parametrize("obj", [Percentage(42), EvenPercentage(4), Identifier("abc"), LegacyPercentage(5)])
def test_copy_pickle_replace_hash(obj):
    assert pickle.loads(pickle.dumps(obj)) == obj
    assert type(pickle.loads(pickle.dumps(obj))) is type(obj)
    assert copy.copy(obj) == obj and copy.deepcopy(obj) == obj
    assert dataclasses.replace(obj, value=obj.value) == obj
    assert hash(obj) == hash(copy.copy(obj))


def test_replace_validates():
    with pytest.raises(ValueError):
        dataclasses.replace(Percentage(1), value=101)


@pytest.mark.parametrize("base", [BoundedInteger, BoundedString])
def test_base_classes_cannot_be_instantiated(base):
    with pytest.raises(TypeError, match="cannot be instantiated directly"):
        base("x")


@pytest.mark.parametrize("kwargs", [{}, dict(min_value=1), dict(max_value=1)])
def test_bounded_integer_subclass_needs_bounds(kwargs):
    with pytest.raises(TypeError, match="needs bounds"):
        type("Foo", (BoundedInteger,), {}, **kwargs)


def test_bounded_string_subclass_needs_bounds():
    with pytest.raises(TypeError, match="needs bounds"):
        type("Foo", (BoundedString,), {}, min_length=1)


@pytest.mark.parametrize("kwargs", [dict(min_value=5, max_value=1), dict(min_value=0.5, max_value=1)])
def test_bounded_integer_subclass_invalid_bounds(kwargs):
    with pytest.raises(ValueError):
        type("Foo", (BoundedInteger,), {}, **kwargs)


@pytest.mark.parametrize("kwargs", [dict(min_length=5, max_length=1), dict(min_length=-1, max_length=1),
                                    dict(min_length=0, max_length=1, pattern=5)])
def test_bounded_string_subclass_invalid_bounds(kwargs):
    with pytest.raises(ValueError):
        type("Foo", (BoundedString,), {}, **kwargs)


def test_unknown_class_keyword_is_rejected():
    with pytest.raises(TypeError):
        type("Foo", (BoundedInteger,), {}, min_valeu=0, max_value=1)


def test_decorated_class_is_a_bounded_integer_subclass():
    assert issubclass(LegacyPercentage, BoundedInteger)
    assert LegacyPercentage.__name__ == "LegacyPercentage" and LegacyPercentage.__module__ == __name__
    assert str(LegacyPercentage(5)) == "5%"
    assert repr(LegacyPercentage(5)) == "LegacyPercentage(value=5)"


def test_decorated_class_keeps_its_bases():
    class Doubler:
        def double(self):
            return self * 2

    @bounded_integer(min_value=0, max_value=100)
    class Foo(Doubler):
        ...

    assert Foo(3).double() == Foo(6)
    assert issubclass(Foo, Doubler)
