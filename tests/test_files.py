from pathlib import Path

from dumbo_utils import files


def test_load_file():
    expected = (Path(__file__).parent.parent / "LICENSE").read_text()
    assert files.load_file(__file__, "../LICENSE") == expected
