# -*- coding: utf-8 -*-
"""Tests for per provider credential storage."""
from myddns.config.config import DnsConfig
from myddns.web.save import merge_dns_creds
from myddns.web.writing import mask_value, get_dns_creds_masked


def _conf(provider, cid, secret, creds=None):
    return DnsConfig(
        name="c1",
        dns={"name": provider, "id": cid, "secret": secret, "ext_param": ""},
        creds=creds,
    )


def test_mask_value():
    assert mask_value("alidns", "LTAI5tXXXXXXXX") == "LTA" + "*" * 11
    assert mask_value("alidns", "abc") == "abc"
    assert mask_value("callback", "abcdef") == "abcdef"


def test_creds_roundtrip_in_yaml_dict():
    conf = _conf("alidns", "LTAI5tReal", "secret-real", creds={
        "alidns": {"id": "LTAI5tReal", "secret": "secret-real", "extparam": ""},
        "cloudflare": {"id": "cf-token", "secret": "", "extparam": ""},
    })
    data = conf.to_dict()
    assert data["dns"]["creds"]["cloudflare"]["id"] == "cf-token"
    back = DnsConfig.from_dict(data)
    assert back.creds["alidns"]["secret"] == "secret-real"
    assert back.creds["cloudflare"]["id"] == "cf-token"


def test_no_creds_key_when_empty():
    data = _conf("alidns", "a", "b").to_dict()
    assert "creds" not in data["dns"]


def test_switch_provider_keeps_old_creds_and_restores_masked():
    old = _conf("alidns", "LTAI5tReal", "secret-real")
    submitted = {
        "alidns": {"id": mask_value("alidns", "LTAI5tReal"), "secret": mask_value("alidns", "secret-real"), "extparam": ""},
        "cloudflare": {"id": "cf-token-1234", "secret": "", "extparam": ""},
    }
    merged = merge_dns_creds({"alidns": old.dns}, submitted, "cloudflare", {"id": "cf-token-1234"})
    assert merged["alidns"]["id"] == "LTAI5tReal"
    assert merged["alidns"]["secret"] == "secret-real"
    assert merged["cloudflare"]["id"] == "cf-token-1234"


def test_never_write_mask_value_into_config():
    old = _conf("alidns", "LTAI5tReal", "secret-real")
    masked = mask_value("alidns", "LTAI5tReal")
    merged = merge_dns_creds({"alidns": old.dns}, {"alidns": {"id": masked, "secret": masked, "extparam": ""}}, "alidns", {"id": masked})
    assert merged["alidns"]["id"] == "LTAI5tReal"


def test_new_provider_without_history_is_empty():
    merged = merge_dns_creds({}, {"cloudflare": {"id": "", "secret": "", "extparam": ""}}, "cloudflare", {})
    assert merged == {}


def test_other_provider_not_overwritten_by_switch():
    old_creds = {"alidns": {"id": "A", "secret": "B", "extparam": ""}}
    submitted = {"alidns": {"id": "A", "secret": "B", "extparam": ""}, "dnspod": {"id": "new", "secret": "s", "extparam": ""}}
    merged = merge_dns_creds(old_creds, submitted, "dnspod", {})
    assert merged["alidns"]["id"] == "A"
    assert merged["dnspod"]["id"] == "new"


def test_get_dns_creds_masked_always_has_current():
    conf = _conf("alidns", "LTAI5tReal", "secret-real")
    masked = get_dns_creds_masked(conf)
    assert masked["alidns"]["id"] == mask_value("alidns", "LTAI5tReal")
    assert masked["alidns"]["secret"] == mask_value("alidns", "secret-real")
