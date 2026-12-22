import base64
import binascii
import json
import zlib


def compress_object_for_url(obj: object, *, suffix: str = '%21') -> str:
    """Serialize a JSON-compatible object into a compact string for a URL, followed by `suffix`."""
    json_dump = json.dumps(obj, separators=(',', ':')).encode()
    json_dump = base64.b64encode(json_dump)
    return base64.b64encode(zlib.compress(json_dump)).decode() + suffix


def decompress_object_from_url(data: str, *, suffix: str = '%21') -> object:
    """Inverse of `compress_object_for_url`: `suffix` is removed if present. Raise ValueError on invalid data."""
    if suffix and data.endswith(suffix):
        data = data[:-len(suffix)]
    try:
        json_dump = zlib.decompress(base64.b64decode(data, validate=True))
        return json.loads(base64.b64decode(json_dump, validate=True))
    except (binascii.Error, zlib.error, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ValueError(f"Invalid compressed object: {e}") from e
