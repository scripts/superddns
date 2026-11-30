"""Config YAML format (yaml.v3 lowercase keys)."""

from myddns.config.config import Config, DnsConfig

GO_STYLE_YAML = """\
dnsconf:
    - ipv4:
        enable: true
        gettype: url
        url: https://myip.ipip.net
        netinterface: ""
        cmd: ""
        domains:
            - test.example.com
      ipv6:
        enable: false
        gettype: netInterface
        url: https://speed.neu6.edu.cn/getIP.php
        netinterface: ""
        cmd: ""
        ipv6reg: ""
        domains: []
      dns:
        name: alidns
        id: id123
        secret: secret456
        extparam: ""
      ttl: "600"
username: admin
password: $2a$10$abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ01234
webhookurl: ""
webhookrequestbody: ""
webhookheaders: ""
notallowwanaccess: true
"""


def test_load_go_style_yaml(tmp_path, monkeypatch):
    import yaml
    from myddns.config import config as cfg

    path = tmp_path / "config.yaml"
    path.write_text(GO_STYLE_YAML, encoding="utf-8")
    monkeypatch.setenv("DDNS_CONFIG_FILE_PATH", str(path))
    cfg._cache_config = None
    cfg._cache_err = None
    try:
        conf, err = cfg.get_config_cached()
        assert err is None
        assert len(conf.dns_conf) == 1
        dc = conf.dns_conf[0]
        assert dc.dns["name"] == "alidns"
        assert dc.dns["id"] == "id123"
        assert dc.ipv4["enable"] is True
        assert dc.ipv4["get_type"] == "url"
        assert dc.ipv4["domains"] == ["test.example.com"]
        assert dc.ttl == "600"
        assert conf.username == "admin"
        assert conf.not_allow_wan_access is True
    finally:
        cfg._cache_config = None
        cfg._cache_err = None


def test_save_roundtrip(isolated_config):
    from myddns.config import config as cfg

    conf = Config()
    conf.username = "admin"
    conf.password = "x"
    dc = DnsConfig(name="", ttl="300")
    dc.dns = {"name": "dnspod", "id": "1", "secret": "2", "ext_param": ""}
    dc.ipv4["enable"] = True
    dc.ipv4["domains"] = ["a.example.com"]
    conf.dns_conf = [dc]
    assert conf.save_config() is None

    conf2, err = cfg.get_config_cached()
    assert err is None
    assert conf2.dns_conf[0].dns["name"] == "dnspod"
    assert conf2.dns_conf[0].ipv4["domains"] == ["a.example.com"]
    assert conf2.dns_conf[0].ttl == "300"