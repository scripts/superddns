"""string tests."""

import pytest

from myddns.util.string_util import to_hostname, write_string


@pytest.mark.parametrize("parts,expected", [
    (["hello", "world"], "helloworld"),
    (["", "test"], "test"),
    (["hello", " ", "world"], "hello world"),
    ([""], ""),
])
def test_write_string(parts, expected):
    assert write_string(*parts) == expected


@pytest.mark.parametrize("inp,expected", [
    ("https://www.example.com", "www.example.com"),
    ("www.example.com/path", "www.example.com"),
    ("https://www.example.com/path", "www.example.com"),
])
def test_to_hostname(inp, expected):
    assert to_hostname(inp) == expected