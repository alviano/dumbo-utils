import tomllib
from pathlib import Path

import dumbo_utils


def test_version_matches_pyproject():
    pyproject = tomllib.loads((Path(__file__).parent.parent / "pyproject.toml").read_text())
    assert dumbo_utils.__version__ == pyproject["project"]["version"]


def test_version_when_not_installed(monkeypatch):
    import importlib
    import importlib.metadata

    def not_installed(name):
        raise importlib.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(importlib.metadata, "version", not_installed)
    try:
        assert importlib.reload(dumbo_utils).__version__ == "0+unknown"
    finally:
        monkeypatch.undo()
        importlib.reload(dumbo_utils)
    assert dumbo_utils.__version__ != "0+unknown"
