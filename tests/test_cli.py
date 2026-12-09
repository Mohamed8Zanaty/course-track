import pytest
import typer

from coursetrack.cli import _parse_positions


def test_list():
    assert _parse_positions(["1", "2", "3"]) == [1, 2, 3]


def test_range():
    assert _parse_positions(["1-5"]) == [1, 2, 3, 4, 5]


def test_mixed():
    assert _parse_positions(["1-3", "7", "10-12"]) == [1, 2, 3, 7, 10, 11, 12]


def test_sorts_and_dedupes():
    assert _parse_positions(["3", "1", "2", "2", "1-3"]) == [1, 2, 3]


def test_invalid():
    for bad in ["0", "0-3", "5-2", "abc", "1-x"]:
        with pytest.raises(typer.BadParameter):
            _parse_positions([bad])