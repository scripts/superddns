"""DnsConfig createdat/updatedat persistence and signature stability."""

from myddns.config.config import DnsConfig


def test_timestamps_roundtrip():
    c = DnsConfig(
        name="home",
        created_at="2026-01-01 00:00:00",
        updated_at="2026-01-02 03:04:05",
    )
    d = c.to_dict()
    assert d["createdat"] == "2026-01-01 00:00:00"
    assert d["updatedat"] == "2026-01-02 03:04:05"

    c2 = DnsConfig.from_dict(d)
    assert c2.created_at == "2026-01-01 00:00:00"
    assert c2.updated_at == "2026-01-02 03:04:05"


def test_timestamps_absent_when_empty():
    c = DnsConfig(name="home")
    d = c.to_dict()
    assert "createdat" not in d
    assert "updatedat" not in d
    c2 = DnsConfig.from_dict(d)
    assert c2.created_at == ""
    assert c2.updated_at == ""


def test_signature_ignores_timestamps():
    from myddns.web.save import _conf_signature

    a = DnsConfig(name="home", created_at="2026-01-01 00:00:00", updated_at="2026-01-01 00:00:00")
    a.dns["name"] = "alidns"
    a.dns["id"] = "abc123"
    b = DnsConfig(name="home", created_at="2026-06-01 00:00:00", updated_at="2026-06-02 00:00:00")
    b.dns["name"] = "alidns"
    b.dns["id"] = "abc123"
    assert _conf_signature(a) == _conf_signature(b)

    b.dns["id"] = "changed"
    assert _conf_signature(a) != _conf_signature(b)
