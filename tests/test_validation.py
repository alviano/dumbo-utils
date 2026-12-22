import pytest

from dumbo_utils.validation import pattern, validate_does_not_have_attributes


def test_pattern_matches_whole_string():
    p = pattern(r"[a-z]+")
    assert p("abc")
    assert not p("abc1")
    assert not p("")


def test_pattern_any():
    assert pattern(r".*")("anything at all")


def test_validate_does_not_have_attributes():
    class Foo:
        bar = 1

    validate_does_not_have_attributes(Foo, ["baz"])
    with pytest.raises(ValueError):
        validate_does_not_have_attributes(Foo, ["bar"])
