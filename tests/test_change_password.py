# -*- coding: utf-8 -*-
"""Tests for password change and non-clearable audit logs."""
import json
import time

import bcrypt
import pytest

from myddns.config import config as cfg
from myddns.config.config import Config
from myddns.util import stats
from myddns.util.bcrypt_util import password_ok
from myddns.web import basic
from myddns.web.app import create_app

OLD = "Old1234!@#abc"
NEW = "New5678!@#xyz"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DDNS_CONFIG_FILE_PATH", str(tmp_path / "config.yaml"))
    cfg._cache_config = None
    cfg._cache_err = None
    stats._store = None
    conf = Config()
    conf.username = "admin"
    conf.password = bcrypt.hashpw(OLD.encode(), bcrypt.gensalt()).decode()
    conf.not_allow_wan_access = False
    assert conf.save_config() is None

    basic.cookie_in_system = {"value": "tok", "expires": time.time() + 3600}
    app = create_app()
    c = app.test_client()
    c.set_cookie("token", "tok")
    yield c, conf
    cfg._cache_config = None
    cfg._cache_err = None
    stats._store = None


def _post(client, payload):
    resp = client.post("/changePassword", data=json.dumps(payload),
                       content_type="application/json")
    return resp, json.loads(resp.get_data(as_text=True))


def test_change_password_ok(client):
    c, conf = client
    resp, body = _post(c, {"OldPassword": OLD, "NewPassword": NEW})
    assert body["Code"] == 200
    cur = cfg.get_config_cached()[0]
    assert password_ok(cur.password, NEW)
    assert not password_ok(cur.password, OLD)

    # Persisted value is the new password, hashed
    saved = cfg.get_config_cached()[0]
    assert password_ok(saved.password, NEW)
    assert saved.password != NEW

    actions = [a.get("action") for a in stats.get_audit_logs()]
    assert "audit.change_password" in actions


def test_wrong_old_password(client):
    c, conf = client
    before = conf.password
    resp, body = _post(c, {"OldPassword": "Wrong!123", "NewPassword": NEW})
    assert body["Code"] == 500
    assert conf.password == before
    actions = [a.get("action") for a in stats.get_audit_logs()]
    assert "audit.change_password_failed" in actions


def test_weak_or_same_password(client):
    c, conf = client
    _, body = _post(c, {"OldPassword": OLD, "NewPassword": "123456"})
    assert body["Code"] == 500  # entropy too low

    _, body = _post(c, {"OldPassword": OLD, "NewPassword": OLD})
    assert body["Code"] == 500  # same as current


def test_audit_logs_cannot_be_cleared(client):
    c, conf = client
    stats.record_audit("audit.login_success", "admin", "127.0.0.1")
    count_before = len(stats.get_audit_logs())

    resp = c.post("/clearAuditLog")
    assert resp.status_code == 403

    logs = stats.get_audit_logs()
    assert len(logs) >= count_before
    assert any(a.get("action") == "audit.clear_audit_blocked" for a in logs)
