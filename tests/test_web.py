"""Web end-to-end flow tests (login / writing / save / logs / setLang / logout)."""

import json

import pytest


@pytest.fixture()
def client(isolated_config):
    from myddns.web.app import create_app
    app = create_app()
    return app.test_client()


def _login(client, username="admin", password="Test1234!@#abc"):
    return client.post("/loginFunc", json={"Username": username, "Password": password})


def test_unauthorized_redirect(client):
    r = client.get("/")
    assert r.status_code == 307
    assert r.headers["Location"] == "./login"


def test_login_page(client):
    r = client.get("/login")
    assert r.status_code == 200
    assert b"LoginInit" in r.data or b"Login" in r.data


def test_static_files(client):
    r = client.get("/static/constant.js")
    assert r.status_code == 200
    assert b"DNS_PROVIDERS" in r.data or len(r.data) > 0


def test_login_and_writing(client):
    r = _login(client)
    assert r.get_json()["Code"] == 200
    assert "token=" in r.headers.get("Set-Cookie", "")
    r = client.get("/")
    assert r.status_code == 200
    assert b"reloadConf" in r.data


def test_login_wrong_password(client):
    r = _login(client)
    assert r.get_json()["Code"] == 200
    client.get("/logout")
    r = client.post("/loginFunc", json={"Username": "admin", "Password": "WrongPass123!"})
    assert r.get_json()["Code"] == 500


def test_empty_credentials(client):
    r = client.post("/loginFunc", json={"Username": "", "Password": ""})
    assert r.get_json()["Code"] == 500


def test_save_and_logs(client):
    _login(client)
    dnsconf = [{
        "Name": "", "DnsName": "callback", "DnsID": "", "DnsSecret": "", "DnsExtParam": "",
        "TTL": "", "Ipv4Enable": False, "Ipv4GetType": "url", "Ipv4Url": "",
        "Ipv4NetInterface": "", "Ipv4Cmd": "", "Ipv4Domains": "",
        "Ipv6Enable": False, "Ipv6GetType": "url", "Ipv6Url": "",
        "Ipv6NetInterface": "", "Ipv6Cmd": "", "Ipv6Reg": "", "Ipv6Domains": "",
        "HttpInterface": "",
    }]
    r = client.post("/save", json={
        "Username": "admin", "Password": "", "Lang": "zh", "NotAllowWanAccess": True,
        "WebhookURL": "", "WebhookRequestBody": "", "WebhookHeaders": "", "DnsConf": dnsconf,
    })
    body = r.get_json()
    assert body["result"] == "ok"
    conf_arr = json.loads(body["dnsConf"])
    assert len(conf_arr) == 1 and conf_arr[0]["DnsName"] == "callback"

    r = client.get("/logs")
    assert r.status_code == 200
    assert isinstance(r.get_json(), list)

    r = client.post("/clearLog")
    assert r.status_code == 200
    assert client.get("/logs").get_json() == []


def test_set_lang(client):
    _login(client)
    r = client.post("/setLang", json={"Lang": "en"})
    assert r.get_json() == {"result": "ok", "lang": "en"}


def test_logout(client):
    _login(client)
    r = client.get("/logout")
    assert r.status_code == 302
    r = client.get("/")
    assert r.status_code == 307


def test_hide_id_secret(isolated_config):
    from myddns.config.config import DnsConfig
    from myddns.web.writing import get_hide_id_secret

    c = DnsConfig()
    c.dns = {"name": "alidns", "id": "abcdef123456", "secret": "secret987654", "ext_param": ""}
    id_hide, secret_hide = get_hide_id_secret(c)
    assert id_hide == "abc" + "*" * 9
    assert secret_hide == "sec" + "*" * 9

    c.dns["name"] = "callback"
    assert get_hide_id_secret(c) == ("abcdef123456", "secret987654")