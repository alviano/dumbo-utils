import functools


@functools.cache
def _version() -> str:
    # imported here: importlib.metadata takes ~25 ms to import, too much for every `import dumbo_utils...`
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version("dumbo-utils")
    except PackageNotFoundError:  # running from a source tree that is not installed
        return "0+unknown"


def __getattr__(name: str) -> str:
    if name == "__version__":
        return _version()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
