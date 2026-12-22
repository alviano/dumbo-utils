"""Checked by pyright in CI (see [tool.pyright] in pyproject.toml), and run by pytest.

`assert_type` fails pyright if an inferred type changes. Each `# pyright: ignore[rule]` marks a mistake that pyright
must keep reporting: with reportUnnecessaryTypeIgnoreComment, an ignore that is no longer needed is an error.
"""
from typing import assert_type

import pytest

from dumbo_utils.console import confirm, prompt
from dumbo_utils.primitives import BoundedInteger, BoundedString, PositiveIntegerOrUnbounded


class Percentage(BoundedInteger, min_value=0, max_value=100):
    pass


class OtherPercentage(BoundedInteger, min_value=0, max_value=100):
    pass


class Identifier(BoundedString, min_length=1, max_length=8, pattern=r"[a-z]+"):
    pass


def test_inferred_types():
    p = Percentage(42)
    assert_type(p.value, int)
    assert_type(p + 1, Percentage)
    assert_type(1 + p, Percentage)
    assert_type(p - p, Percentage)
    assert_type(2 * p, Percentage)
    assert_type(-Percentage(0), Percentage)
    assert_type(Percentage.parse("7"), Percentage)
    assert_type(Percentage.of(7), Percentage)
    assert_type(Percentage.min_value(), int)
    assert_type(int(p), int)

    name = Identifier("abc")
    assert_type(name.value, str)
    assert_type(Identifier.parse("x"), Identifier)
    assert_type(name.length, int)
    assert_type(Identifier.pattern(), str)

    assert_type(PositiveIntegerOrUnbounded.of(1) + 1, PositiveIntegerOrUnbounded)
    assert_type(PositiveIntegerOrUnbounded.of(1).int_value, int)


def test_prompt_types():
    import io

    assert_type(prompt.ask("Name", stream=io.StringIO("Ada\n")), str)
    assert_type(prompt.ask("Name", default=None, stream=io.StringIO("\n")), str | None)
    assert_type(confirm.ask("Continue?", stream=io.StringIO("y\n")), bool)


def test_mistakes_are_reported():
    with pytest.raises(ValueError):
        Percentage(5.5)  # pyright: ignore[reportArgumentType]
    with pytest.raises(ValueError):
        Identifier(123)  # pyright: ignore[reportArgumentType]
    with pytest.raises(TypeError):
        Percentage(1) + OtherPercentage(1)  # pyright: ignore[reportOperatorIssue, reportUnusedExpression]
    with pytest.raises(TypeError):
        Percentage(1) * 0.5  # pyright: ignore[reportOperatorIssue, reportUnusedExpression]
    with pytest.raises(TypeError):
        class Typo(BoundedInteger, min_valeu=0, max_value=10):  # pyright: ignore[reportCallIssue, reportGeneralTypeIssues]
            pass
