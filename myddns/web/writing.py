"""writing web handlers."""

import json
import os

from flask import Response

from myddns.config import config as _config
from myddns.config.net_interface import get_net_interface
from myddns.web import basic
from myddns.web.template_render import render

_TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "writing.html")

DISPLAY_COUNT = 3


def get_hide_id_secret(conf):
    dns = conf.dns
    dns_id = dns.get("id", "")
    secret = dns.get("secret", "")
    if len(dns_id) > DISPLAY_COUNT and dns.get("name") != "callback":
        id_hide = dns_id[:DISPLAY_COUNT] + "*" * (len(dns_id) - DISPLAY_COUNT)
    else:
        id_hide = dns_id
    if len(secret) > DISPLAY_COUNT and dns.get("name") != "callback":
        secret_hide = secret[:DISPLAY_COUNT] + "*" * (len(secret) - DISPLAY_COUNT)
    else:
        secret_hide = secret
    return id_hide, secret_hide


def mask_value(provider, value) -> str:
    """Mask a credential by provider rule (callback is not masked) for the UI."""
    v = value or ""
    if len(v) > DISPLAY_COUNT and provider != "callback":
        return v[:DISPLAY_COUNT] + "*" * (len(v) - DISPLAY_COUNT)
    return v


def get_dns_creds_masked(conf) -> dict:
    """Build per-provider masked credentials, always including the active provider."""
    out = {}
    for provider, item in (getattr(conf, "creds", None) or {}).items():
        if not isinstance(item, dict):
            continue
        out[provider] = {
            "id": mask_value(provider, item.get("id", "")),
            "secret": mask_value(provider, item.get("secret", "")),
            "extparam": item.get("extparam", "") or "",
        }
    cur = conf.dns.get("name", "")
    if cur:
        cur_item = {
            "id": mask_value(cur, conf.dns.get("id", "")),
            "secret": mask_value(cur, conf.dns.get("secret", "")),
            "extparam": conf.dns.get("ext_param", "") or "",
        }
        if out.get(cur) != cur_item:
            out[cur] = cur_item
    return out


def get_dns_conf_str(dns_conf) -> str:
    arr = []
    for conf in dns_conf:
        id_hide, secret_hide = get_hide_id_secret(conf)
        arr.append({
            "Name": conf.name,
            "DnsName": conf.dns.get("name", ""),
            "DnsID": id_hide,
            "DnsSecret": secret_hide,
            "DnsExtParam": conf.dns.get("ext_param", ""),
            "TTL": conf.ttl,
            "Ipv4Enable": bool(conf.ipv4.get("enable")),
            "Ipv4GetType": conf.ipv4.get("get_type", ""),
            "Ipv4Url": conf.ipv4.get("url", ""),
            "Ipv4NetInterface": conf.ipv4.get("net_interface", ""),
            "Ipv4Cmd": conf.ipv4.get("cmd", ""),
            "Ipv4Domains": "\r\n".join(conf.ipv4.get("domains") or []),
            "Ipv6Enable": bool(conf.ipv6.get("enable")),
            "Ipv6GetType": conf.ipv6.get("get_type", ""),
            "Ipv6Url": conf.ipv6.get("url", ""),
            "Ipv6NetInterface": conf.ipv6.get("net_interface", ""),
            "Ipv6Cmd": conf.ipv6.get("cmd", ""),
            "Ipv6Reg": conf.ipv6.get("ipv6_reg", ""),
            "Ipv6Domains": "\r\n".join(conf.ipv6.get("domains") or []),
            "HttpInterface": conf.http_interface,
            "CreatedAt": getattr(conf, "created_at", "") or "",
            "UpdatedAt": getattr(conf, "updated_at", "") or "",
            "DnsCreds": get_dns_creds_masked(conf),
        })
    return json.dumps(arr, separators=(",", ":"), ensure_ascii=False)


def writing():
    try:
        with open(_TEMPLATE_PATH, encoding="utf-8") as f:
            tmpl = f.read()
    except OSError as e:
        print("Error happened..")
        print(e)
        return ""

    conf, err = _config.get_config_cached()
    # default: forbid WAN access
    if err is not None:
        conf.not_allow_wan_access = True

    ipv4, ipv6, _ = get_net_interface()

    all_iface_names = {}
    for iface in ipv4:
        all_iface_names[iface["name"]] = True
    for iface in ipv6:
        all_iface_names[iface["name"]] = True
    all_interfaces = [{"name": name, "address": []} for name in all_iface_names]

    ctx = {
        "DnsConf": get_dns_conf_str(conf.dns_conf),
        "NotAllowWanAccess": conf.not_allow_wan_access,
        "Username": conf.username,
        "Lang": conf.lang,
        "WebhookURL": conf.webhook_url,
        "WebhookRequestBody": conf.webhook_request_body,
        "WebhookHeaders": conf.webhook_headers,
        "Version": os.environ.get(basic.VERSION_ENV, ""),
        "Ipv4": ipv4,
        "Ipv6": ipv6,
        "AllInterfaces": all_interfaces,
    }
    return Response(render(tmpl, ctx, js_fields=("DnsConf", "Lang")), mimetype="text/html")