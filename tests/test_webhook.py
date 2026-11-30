"""webhook tests."""

from myddns.config.webhook import extract_headers


def test_extract_headers():
    inp = "\na: foo\nb: bar\nc: foo:bar"
    expected = {"a": "foo", "b": "bar", "c": "foo:bar"}
    assert extract_headers(inp) == expected