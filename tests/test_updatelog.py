# -*- coding: utf-8 -*-
"""Tests for update records and log capture."""
import json

import pytest

from myddns.config.domains import Domain, UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.index import _record_updates
from myddns.util import messages, updatelog


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("DDNS_CONFIG_FILE_PATH", str(tmp_path / "cfg.yaml"))
    updatelog._loaded_path = ""
    updatelog._records.clear()
    yield tmp_path
    updatelog._loaded_path = ""
    updatelog._records.clear()


def test_record_and_list_order(isolated):
    updatelog.record(domain="a.com", status_code="success", provider="alidns")
    updatelog.record(domain="b.com", status_code="failed", provider="dnspod")
    items = updatelog.list_records()
    assert [i["domain"] for i in items] == ["b.com", "a.com"]
    assert items[0]["ts"]


def test_filters_and_summary(isolated):
    updatelog.record(domain="a.com", status_code="success", provider="alidns")
    updatelog.record(domain="a.com", status_code="nothing", provider="alidns")
    updatelog.record(domain="b.com", status_code="failed", provider="dnspod")
    assert [i["domain"] for i in updatelog.list_records(status_code="failed")] == ["b.com"]
    assert len(updatelog.list_records(provider="alidns")) == 2
    assert len(updatelog.list_records(changed_only=True)) == 2
    assert len(updatelog.list_records(keyword="b.com")) == 1
    counts = updatelog.summary()
    assert counts == {"total": 3, "success": 1, "failed": 1, "nothing": 1}
    assert updatelog.providers() == ["alidns", "dnspod"]


def test_persist_and_clear(isolated):
    updatelog.record(domain="a.com", status_code="success")
    path = updatelog.log_path()
    assert path.endswith("supperddns_updates.jsonl")
    with open(path, encoding="utf-8") as f:
        assert json.loads(f.readline())["domain"] == "a.com"

    # Simulate a restart: drop memory state and reload from disk
    updatelog._loaded_path = ""
    updatelog._records.clear()
    assert len(updatelog.list_records()) == 1

    updatelog.clear()
    assert updatelog.list_records() == []
    import os
    assert not os.path.exists(path)


def test_messages_capture():
    messages.capture_start()
    messages.log_raw("raw line")
    messages.log("msg.login_ok_log", "admin")
    lines = messages.capture_take()
    assert len(lines) == 2
    assert lines[0] == "raw line"
    # No accumulation after capture ends
    messages.log_raw("after")
    assert messages.capture_take() == []


class _FakeDomains:
    def __init__(self):
        self.ipv4_addr = "1.2.3.4"
        self.ipv6_addr = ""
        d_ok = Domain(domain_name="example.com", sub_domain="www")
        d_ok.update_status = UPDATED_SUCCESS
        d_bad = Domain(domain_name="example.com", sub_domain="api")
        d_bad.update_status = UPDATED_FAILED
        self.ipv4_domains = [d_ok, d_bad]
        self.ipv6_domains = []


def test_record_updates_writes_detail(isolated):
    domains = _FakeDomains()
    _record_updates(0, "1 - alidns", "alidns", domains, 321, ["line-a", "line-b"])
    items = updatelog.list_records()
    assert [i["status_code"] for i in items] == ["failed", "success"]
    assert items[0]["record_type"] == "A"
    assert items[0]["ip"] == "1.2.3.4"
    assert items[0]["duration_ms"] == 321
    assert "line-b" in items[0]["detail"]
    assert items[0]["domain"] == "api.example.com"
