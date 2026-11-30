"""Credential encryption at rest."""

import io
import os

import pytest
import yaml

from myddns.util import crypto


@pytest.fixture()
def fresh_key(monkeypatch, isolated_config):
    monkeypatch.delenv(crypto.KEY_ENV, raising=False)
    monkeypatch.setattr(crypto, "_cached_key", None)
    return None


def test_encrypt_roundtrip_and_key_file(fresh_key):
    secret = "LTAI-example-secret"
    ct = crypto.encrypt_str(secret, "dns.secret")
    assert ct.startswith(crypto.ENC_PREFIX)
    assert secret not in ct
    assert crypto.decrypt_str(ct, "dns.secret") == secret

    key_path = crypto.key_file_path()
    assert os.path.exists(key_path)
    raw = io.open(key_path, "rb").read().strip()
    assert len(raw) == 64 and all(c in b"0123456789abcdef" for c in raw)


def test_plaintext_passthrough(fresh_key):
    assert crypto.decrypt_str("legacy-plain", "x") == "legacy-plain"
    assert crypto.encrypt_str("", "x") == ""


def test_idempotent_encrypt(fresh_key):
    ct = crypto.encrypt_str("value", "x")
    assert crypto.encrypt_str(ct, "x") == ct


def test_env_key_overrides_file(fresh_key, monkeypatch, tmp_path):
    monkeypatch.setenv(crypto.KEY_ENV, "unit-test-passphrase")
    monkeypatch.setattr(crypto, "_cached_key", None)
    ct = crypto.encrypt_str("value", "x")
    assert crypto.decrypt_str(ct, "x") == "value"
    assert not os.path.exists(crypto.key_file_path())


def test_wrong_key_keeps_ciphertext_and_logs(fresh_key, monkeypatch):
    ct = crypto.encrypt_str("value", "x")
    monkeypatch.setattr(crypto, "_cached_key", None)
    different = bytes(range(32))
    monkeypatch.setattr(crypto, "_cached_key", different)
    assert crypto.open_str(ct, "x") == ct


def test_save_config_encrypts_credentials(isolated_config):
    from myddns.config import config as cfg

    c = cfg.Config()
    d = cfg.DnsConfig(
        name="primary",
        dns={"name": "alidns", "id": "AKID", "secret": "AKSECRET", "ext_param": "EXT"},
        creds={"alidns": {"id": "AKID", "secret": "AKSECRET", "extparam": "EXT"}},
        ipv4={"enable": True, "domains": ["a.example.com"]},
    )
    c.dns_conf.append(d)
    c.username = "admin"
    c.password = "hash"
    c.webhook_url = "https://example.com/hook?token=abc"
    assert c.save_config() is None

    path = os.environ["DDNS_CONFIG_FILE_PATH"]
    raw = io.open(path, encoding="utf-8").read()
    assert "AKSECRET" not in raw
    assert "token=abc" not in raw
    assert crypto.ENC_PREFIX in raw

    data = yaml.safe_load(raw)
    stored = data["dnsconf"][0]["dns"]
    assert stored["secret"].startswith(crypto.ENC_PREFIX)
    assert stored["creds"]["alidns"]["secret"].startswith(crypto.ENC_PREFIX)

    cfg._cache_config = None
    reloaded, err = cfg.get_config_cached()
    assert err is None
    back = reloaded.dns_conf[0]
    assert back.dns["secret"] == "AKSECRET"
    assert back.creds["alidns"]["secret"] == "AKSECRET"
    assert reloaded.webhook_url == "https://example.com/hook?token=abc"
