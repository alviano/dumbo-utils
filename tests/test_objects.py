import pytest

from dumbo_utils.objects import Bunch


def test_bunch():
    bunch = Bunch(foo="bar")
    assert bunch.foo == "bar"


def test_bunch_set_attribute():
    bunch = Bunch()
    bunch.foo = "bar"
    assert bunch["foo"] == "bar"


def test_bunch_missing_attribute():
    with pytest.raises(AttributeError):
        _ = Bunch().foo


def test_bunch_dict_methods():
    bunch = Bunch(foo="bar")
    assert list(bunch.keys()) == ["foo"]
    assert list(bunch.items()) == [("foo", "bar")]
    assert bunch.get("missing", 1) == 1


def test_bunch_delete_attribute():
    bunch = Bunch(foo="bar")
    del bunch.foo
    assert "foo" not in bunch
    with pytest.raises(AttributeError):
        del bunch.foo
