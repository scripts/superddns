"""Tests for statistics dashboard, probe/switch charts data and admin audit logs."""

import pytest


@pytest.fixture()
def client(isolated_config):
    from myddns.web.app import create_app
    app = create_app()
    return app.test_client()


def _login(client, username="admin", password="Test1234!@#abc"):
    return client.post("/loginFunc", json={"Username": username, "Password": password})


def _save_payload(provider):
    return {
        "Username": "admin", "Password": "", "Lang": "zh", "NotAllowWanAccess": True,
        "WebhookURL": "", "WebhookRequestBody": "", "WebhookHeaders": "",
        "DnsConf": [{
            "Name": "", "DnsName": provider, "DnsID": "", "DnsSecret": "tok",
            "DnsExtParam": "", "TTL": "",
            "Ipv4Enable": False, "Ipv4GetType": "url", "Ipv4Url": "",
            "Ipv4NetInterface": "", "Ipv4Cmd": "", "Ipv4Domains": "a.example.com",
            "Ipv6Enable": False, "Ipv6GetType": "url", "Ipv6Url": "",
            "Ipv6NetInterface": "", "Ipv6Cmd": "", "Ipv6Reg": "", "Ipv6Domains": "",
            "HttpInterface": "",
        }],
    }


def test_dashboard_requires_auth(client):
    r = client.get("/dashboard")
    assert r.status_code == 307
    assert r.headers["Location"] == "./login"


def test_dashboard_page(client):
    _login(client)
    r = client.get("/dashboard")
    assert r.status_code == 200
    assert b'data-i18n="ProbeTrend"' in r.data
    assert b'data-i18n="AuditLogs"' in r.data
    assert b"./stats" in r.data and b"./auditLogs" in r.data


def test_stats_empty(client):
    _login(client)
    r = client.get("/stats")
    assert r.status_code == 200
    s = r.get_json()
    assert s["probes"] == [] and s["switches"] == []
    assert s["summary"]["probe_count"] == 0
    assert s["summary"]["totals"] == {"success": 0, "failed": 0, "nothing": 0}


def test_probe_recording_and_summary(client):
    from myddns.util import stats
    _login(client)
    stats.record_probe("dnspod", "1.2.3.4", "", 2, 1, 3)
    stats.record_probe("alidns", "5.6.7.8", "::1", 0, 0, 1)
    s = client.get("/stats").get_json()
    assert s["summary"]["probe_count"] == 2
    assert s["summary"]["totals"] == {"success": 2, "failed": 1, "nothing": 4}
    assert s["summary"]["by_provider"] == {"dnspod": 1, "alidns": 1}
    assert s["summary"]["last"]["provider"] == "alidns"
    assert s["summary"]["last"]["ipv6"] == "::1"
    assert all("ts" in p for p in s["probes"])


def test_provider_switch_recorded_on_save(client):
    _login(client)
    assert client.post("/save", json=_save_payload("cloudflare")).get_json()["result"] == "ok"
    assert client.post("/save", json=_save_payload("dnspod")).get_json()["result"] == "ok"
    s = client.get("/stats").get_json()
    assert s["summary"]["switch_count"] == 1
    sw = s["switches"][0]
    assert sw["from"] == "cloudflare" and sw["to"] == "dnspod"
    assert sw["username"] == "admin"


def test_same_provider_save_no_switch(client):
    _login(client)
    client.post("/save", json=_save_payload("dnspod"))
    client.post("/save", json=_save_payload("dnspod"))
    s = client.get("/stats").get_json()
    assert s["summary"]["switch_count"] == 0


def test_audit_login_logout(client):
    _login(client)
    client.get("/logout")
    # after logout the session is gone -> auditLogs redirects; check via store
    from myddns.util import stats
    actions = [a["action"] for a in stats.get_audit_logs()]
    assert "audit.init_account" in actions
    assert "audit.login_success" in actions
    assert "audit.logout" in actions


def test_audit_failed_login(client):
    _login(client)
    client.get("/logout")
    client.post("/loginFunc", json={"Username": "admin", "Password": "WrongPass123!"})
    from myddns.util import stats
    logs = stats.get_audit_logs()
    assert any(a["action"] == "audit.login_failed" for a in logs)


def test_audit_save_and_clear(client):
    _login(client)
    client.post("/save", json=_save_payload("callback"))
    logs = client.get("/auditLogs").get_json()
    assert any(a["action"] == "audit.save_config" for a in logs)
    assert logs[0]["action"] == "audit.save_config"  # newest first
    # Audit logs are permanent: clearing from the page is rejected
    r = client.post("/clearAuditLog")
    assert r.status_code == 403
    logs = client.get("/auditLogs").get_json()
    assert any(a["action"] == "audit.save_config" for a in logs)
    assert logs[0]["action"] == "audit.clear_audit_blocked"
    assert logs[0]["username"] == "admin"


def test_audit_logs_require_auth(client):
    r = client.get("/auditLogs")
    assert r.status_code == 307
    r = client.get("/stats")
    assert r.status_code == 307


def test_stats_persistence(isolated_config, tmp_path):
    from myddns.util import stats
    stats.record_probe("dnspod", "1.2.3.4", "", 1, 0, 0)
    stats.record_audit("audit.login_success", "admin", "127.0.0.1")
    assert (tmp_path / "myddns_stats.json").exists()
    stats._store = None  # simulate process restart
    s = stats.get_stats()
    assert s["summary"]["probe_count"] == 1
    assert stats.get_audit_logs()[0]["action"] == "audit.login_success"