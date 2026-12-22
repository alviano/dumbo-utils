"""Print pins for the oldest dependency versions that pyproject.toml allows, e.g. rich>=14.3.3,<16 -> rich==14.3.3."""
import re
import sys
import tomllib
from pathlib import Path

pyproject = tomllib.loads(Path(sys.argv[1] if len(sys.argv) > 1 else "pyproject.toml").read_text())
for requirement in pyproject["project"]["dependencies"]:
    match = re.fullmatch(r"\s*([A-Za-z0-9._-]+)\s*>=\s*([^,;\s]+).*", requirement)
    if match is None:
        sys.exit(f"cannot find a lower bound (>=) in {requirement!r}")
    print(f"{match[1]}=={match[2]}")
