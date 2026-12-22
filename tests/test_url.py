import pytest

from dumbo_utils.url import compress_object_for_url, decompress_object_from_url


def test_compress_object_for_url():
    assert compress_object_for_url({"foo": "bar"}) == "eJxLrfTKTTKyyPTP9MqMjPDMTAu0tQUASdgGyg==%21"


def test_compress_object_for_url_custom_suffix():
    assert compress_object_for_url({"foo": "bar"}, suffix="") == "eJxLrfTKTTKyyPTP9MqMjPDMTAu0tQUASdgGyg=="
    assert compress_object_for_url({"foo": "bar"}, suffix="!") == "eJxLrfTKTTKyyPTP9MqMjPDMTAu0tQUASdgGyg==!"


@pytest.mark.parametrize("obj", [{"foo": "bar"}, [1, 2.5, None, True], "text", 42, {"nested": {"list": [{"a": "è"}]}}])
def test_decompress_object_from_url_round_trip(obj):
    assert decompress_object_from_url(compress_object_for_url(obj)) == obj
    assert decompress_object_from_url(compress_object_for_url(obj, suffix="!"), suffix="!") == obj
    assert decompress_object_from_url(compress_object_for_url(obj, suffix=""), suffix="") == obj


def test_decompress_object_from_url_without_suffix():
    assert decompress_object_from_url("eJxLrfTKTTKyyPTP9MqMjPDMTAu0tQUASdgGyg==") == {"foo": "bar"}


@pytest.mark.parametrize("data", ["", "not base64!", "aGVsbG8=", "eJxLrfTKTTKyyPTP9MqMjPDMTAu0tQUASdgG"])
def test_decompress_object_from_url_invalid(data):
    with pytest.raises(ValueError, match="Invalid compressed object"):
        decompress_object_from_url(data)
