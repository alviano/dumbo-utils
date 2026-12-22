import pytest

from dumbo_utils.validation import pattern, validate, validate_does_not_have_attributes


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


@pytest.mark.parametrize("regex", [r".*", r"[a-z]*"])
@pytest.mark.parametrize("value", [None, 123, b"abc", ["abc"]])
def test_pattern_rejects_non_strings(regex, value):
    assert not pattern(regex)(value)


def test_pattern_none_raises_value_error_with_enforce_not_none_false():
    with pytest.raises(ValueError):
        validate("code", None, custom=pattern(r"[A-Z]+"), enforce_not_none=False)
