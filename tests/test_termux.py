"""termux tests."""

from myddns.util.termux import is_termux


def test_is_termux(monkeypatch):
    monkeypatch.setenv("PREFIX", "/data/data/com.termux/files/usr")
    assert is_termux() is True
    monkeypatch.delenv("PREFIX", raising=False)
    assert is_termux() is False