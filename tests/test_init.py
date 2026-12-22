import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

import dumbo_utils


def test_version_matches_pyproject():
    pyproject = tomllib.loads((Path(__file__).parent.parent / "pyproject.toml").read_text())
    assert dumbo_utils.__version__ == pyproject["project"]["version"]


def test_version_when_not_installed(monkeypatch):
    import importlib.metadata

    def not_installed(name):
        raise importlib.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(importlib.metadata, "version", not_installed)
    dumbo_utils._version.cache_clear()
    try:
        assert dumbo_utils.__version__ == "0+unknown"
    finally:
        monkeypatch.undo()
        dumbo_utils._version.cache_clear()
    assert dumbo_utils.__version__ != "0+unknown"


def test_unknown_attribute():
    with pytest.raises(AttributeError, match="no attribute 'missing'"):
        _ = dumbo_utils.missing  # type: ignore[attr-defined]


def test_importing_the_package_does_not_import_importlib_metadata():
    code = "import sys, dumbo_utils, dumbo_utils.url; print('importlib.metadata' in sys.modules)"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "False"
