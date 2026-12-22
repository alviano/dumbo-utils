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


# --- validate ---------------------------------------------------------------

from dumbo_utils.validation import ValidationError  # noqa: E402


@pytest.mark.parametrize("value, kwargs", [
    (5, dict(equals=5)),
    (False, dict(equals=False)),
    (5, dict(instance_of=int)),
    (5, dict(instance_of=(str, int))),
    (bool, dict(subclass_of=int)),
    (2, dict(is_in=[1, 2, 3])),
    ("abc", dict(contains="b")),
    ({1}, dict(subset_of={1, 2})),
    ({1, 2}, dict(superset_of={1})),
    (5, dict(min_value=5, max_value=5)),
    (5, dict(min_value=4, min_strict=True, max_value=6, max_strict=True)),
    ("", dict(empty=True)),
    ("a", dict(empty=False)),
    ("abc", dict(length=3, min_len=3, max_len=3)),
    (5, dict(custom=lambda x: True)),
    (5, dict(custom=lambda x: None)),
    (5, dict(custom=[lambda x: True, lambda x: None])),
])
def test_validate_accepts(value, kwargs):
    validate("x", value, **kwargs)


@pytest.mark.parametrize("value, kwargs, details", [
    (4, dict(equals=5), "x == 5 does not hold for x=4."),
    ("5", dict(instance_of=int), "Value should be an instance of"),
    (int, dict(subclass_of=str), "Value should be a subclass of"),
    (5, dict(subclass_of=int), "Value should be a subclass of"),
    (4, dict(is_in=[1, 2, 3]), "x in [1, 2, 3] does not hold for x=4."),
    ("abc", dict(contains="z"), "'z' in x does not hold"),
    ({3}, dict(subset_of={1, 2}), "unsupported: {3}"),
    ({1}, dict(superset_of={1, 2}), "missing: {2}"),
    (4, dict(min_value=5), "x >= 5 does not hold for x=4."),
    (5, dict(min_value=5, min_strict=True), "x > 5 does not hold for x=5."),
    (6, dict(max_value=5), "x <= 5 does not hold for x=6."),
    (5, dict(max_value=5, max_strict=True), "x < 5 does not hold for x=5."),
    ("a", dict(empty=True), "len(x) == 0"),
    ("", dict(empty=False), "len(x) > 0"),
    ("ab", dict(length=3), "len(x) == 3 does not hold"),
    ("ab", dict(min_len=3), "len(x) >= 3 does not hold"),
    ("abcd", dict(max_len=3), "len(x) <= 3 does not hold"),
    (5, dict(custom=lambda x: False), "returned [False] for value 5."),
    (5, dict(custom=lambda x: 0), "returned [0]"),
    (5, dict(custom=lambda x: "yes"), "returned ['yes']"),
    (5, dict(custom=[lambda x: True, lambda x: False]), "returned [False]"),
])
def test_validate_rejects_with_value_error(value, kwargs, details):
    with pytest.raises(ValidationError) as error:
        validate("x", value, **kwargs)
    assert isinstance(error.value, ValueError)
    assert details in str(error.value)
    assert str(error.value).startswith(f"Error validating [x={value!r}]. ")
    assert error.value.name == "x" and error.value.value == value


def test_validate_none():
    with pytest.raises(ValueError, match="must be non-None"):
        validate("x", None)
    with pytest.raises(ValueError):
        validate("x", None, min_value=1)
    # enforce_not_none=False: built-in checks are skipped, custom checks still run
    validate("x", None, enforce_not_none=False, min_value=1, max_len=3, equals=5)
    with pytest.raises(ValueError, match="returned"):
        validate("x", None, enforce_not_none=False, custom=lambda x: x is not None)


def test_validate_wraps_exceptions_in_value_error():
    with pytest.raises(ValidationError, match="raised TypeError") as error:
        validate("x", "a", min_value=3)
    assert isinstance(error.value.__cause__, TypeError)

    def boom(value):
        raise KeyError("missing")

    with pytest.raises(ValidationError, match=r"Function \[boom\] raised KeyError") as error:
        validate("x", 5, custom=boom)
    assert isinstance(error.value.__cause__, KeyError)


def test_validate_custom_with_message():
    with pytest.raises(ValidationError, match="^must be even. Error validating"):
        validate("x", 3, custom=(lambda x: x % 2 == 0, "must be even"))
    with pytest.raises(ValidationError, match="^must be even. Error validating"):
        validate("x", 3, custom=[lambda x: x > 0, (lambda x: x % 2 == 0, "must be even")], help_msg="other")
    with pytest.raises(ValidationError, match="^positive. Error validating"):
        validate("x", -2, custom=[lambda x: x > 0, (lambda x: x % 2 == 0, "must be even")], help_msg="positive")


@pytest.mark.parametrize("custom", ["not callable", 5, [5], [(lambda x: True, 5)]])
def test_validate_invalid_custom(custom):
    with pytest.raises(TypeError):
        validate("x", 5, custom=custom)


def test_validate_help_msg():
    with pytest.raises(ValidationError, match=r"^Too low\. Error validating \[x=4\]\. x >= 5"):
        validate("x", 4, min_value=5, help_msg="Too low")


def test_validate_help_msg_formatting():
    with pytest.raises(ValidationError, match=r"^bad amount \(code 7\) for x=4\. ") as error:
        validate("x", 4, min_value=5, help_msg="{message} (code {code}) for {var_name}={var_value}",
                 message="bad amount", code=7)
    assert error.value.context == {"message": "bad amount", "code": 7}
    assert error.value.help_msg == "bad amount (code 7) for x=4"


def test_validate_help_msg_with_unknown_placeholder_is_kept_as_is():
    with pytest.raises(ValidationError, match=r"^\{unknown\}\. Error validating"):
        validate("x", 4, min_value=5, help_msg="{unknown}")


def test_validate_context_args_require_help_msg():
    with pytest.raises(ValueError, match="Keyword context arguments"):
        validate("x", 5, message="unused")


def test_validate_error_type():
    class TooSmall(ValidationError):
        ...

    with pytest.raises(TooSmall):
        validate("x", 4, min_value=5, error_type=TooSmall)
    with pytest.raises(TypeError):
        validate("x", 4, min_value=5, error_type=ValueError)
