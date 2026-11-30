"""DNS scheduler / registry tests."""

import yaml


def test_provider_registry():
    from myddns.dns import index
    assert len(index._PROVIDERS) == 26
    assert len(index.ADDRESSES) == 16
    expected = {
        "alidns", "aliesa", "tencentcloud", "trafficroute", "dnspod", "dnsla",
        "cloudflare", "huaweicloud", "callback", "baiducloud", "porkbun", "godaddy",
        "namecheap", "namesilo", "vercel", "dynadot", "dynv6", "spaceship",
        "nowcn", "eranet", "tnethk", "gcore", "edgeone", "name_com",
        "cloudns", "desec",
    }
    assert set(index._PROVIDERS) == expected


def test_run_once_disabled(isolated_config, tmp_path):
    """RunOnce with ipv4/ipv6 disabled must not touch the network or fail."""
    import os
    from myddns.config import config as cfg
    from myddns.dns import index

    conf_data = {
        "dnsconf": [{
            "ipv4": {"enable": False, "gettype": "url", "url": "", "domains": []},
            "ipv6": {"enable": False, "gettype": "url", "url": "", "domains": []},
            "dns": {"name": "callback", "id": "", "secret": "", "extparam": ""},
            "ttl": "",
        }],
        "username": "admin",
        "password": "x",
        "notallowwanaccess": True,
    }
    path = os.environ["DDNS_CONFIG_FILE_PATH"]
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(conf_data, f, allow_unicode=True)
    cfg._cache_config = None
    cfg._cache_err = None

    index.ipcache = []
    index.run_once()
    assert len(index.ipcache) == 1
    from myddns.util.ip_cache import force_compare
    assert force_compare.value is False


def test_callback_multi_replace():
    from myddns.dns.callback import multi_replace
    # single-pass replacement must not re-replace inserted values
    out = multi_replace("#{a} #{b}", {"#{a}": "#{b}", "#{b}": "X"})
    assert out == "#{b} X"


def test_removed_providers_absent():
    """Rainyun / HiPM DNSMgr / IBM NS1 are removed and must not be registered."""
    from myddns.dns import index
    for name in ("rainyun", "hipmdnsmgr", "nsone"):
        assert name not in index._PROVIDERS
