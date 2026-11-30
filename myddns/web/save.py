"""save web handlers."""

import datetime
import json
import threading

from flask import Response, request

from myddns.config import config as _config
from myddns.config.config import DnsConfig
from myddns.util.ip_cache import force_compare
from myddns.util.messages import init_log_lang, log, log_str
from myddns.util.ordinal import ordinal
from myddns.util.string_util import split_lines
from myddns.web.writing import get_dns_conf_str, get_hide_id_secret, mask_value

_JS_FIELDS = (
    "Name", "DnsName", "DnsID", "DnsSecret", "DnsExtParam", "TTL",
    "Ipv4Enable", "Ipv4GetType", "Ipv4Url", "Ipv4NetInterface", "Ipv4Cmd", "Ipv4Domains",
    "Ipv6Enable", "Ipv6GetType", "Ipv6Url", "Ipv6NetInterface", "Ipv6Cmd", "Ipv6Reg", "Ipv6Domains",
    "HttpInterface",
)


def _now_str() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def merge_dns_creds(old_creds, submitted, cur, current_values):
    """Merge credentials per provider: masked values restore the real secret."""
    merged = {}
    for provider, item in (old_creds or {}).items():
        if isinstance(item, dict):
            merged[provider] = {
                "id": item.get("id", "") or "",
                "secret": item.get("secret", "") or "",
                "extparam": item.get("extparam", "") or "",
            }

    def restore(provider, base, raw):
        out = {}
        for key in ("id", "secret", "extparam"):
            val = (raw.get(key, "") or "").strip() if isinstance(raw, dict) else ""
            old_val = (base or {}).get(key, "") or ""
            if val and old_val and val == mask_value(provider, old_val):
                out[key] = old_val
            else:
                out[key] = val
        return out

    if isinstance(submitted, dict):
        for provider, raw in submitted.items():
            if not isinstance(raw, dict) or provider == cur:
                continue
            merged[provider] = restore(provider, merged.get(provider), raw)
        if cur:
            merged[cur] = restore(cur, merged.get(cur), submitted.get(cur))

    if cur and (not isinstance(submitted, dict) or cur not in submitted):
        # Compatible with old requests that carry no DnsCreds
        merged[cur] = {
            "id": (current_values or {}).get("id", "") or "",
            "secret": (current_values or {}).get("secret", "") or "",
            "extparam": (current_values or {}).get("extparam", "") or "",
        }

    return {
        p: v for p, v in merged.items()
        if v and (v.get("id") or v.get("secret") or v.get("extparam"))
    }


def _conf_signature(c: DnsConfig) -> str:
    """Signature of a config, used to decide whether updated_at must be refreshed."""
    return json.dumps(
        {
            "name": c.name,
            "dns": c.dns,
            "ttl": c.ttl,
            "ipv4": c.ipv4,
            "ipv6": c.ipv6,
            "http_interface": c.http_interface,
        },
        sort_keys=True,
        ensure_ascii=False,
        default=str,
    )


def _is_empty_conf(v: dict) -> bool:
    for k in _JS_FIELDS:
        val = v.get(k)
        if k in ("Ipv4Enable", "Ipv6Enable"):
            if val:
                return False
        elif val:
            return False
    return True


def save():
    result = check_and_save()
    dns_conf_json_str = "[]"
    if result == "ok":
        conf, _ = _config.get_config_cached()
        dns_conf_json_str = get_dns_conf_str(conf.dns_conf)
    byt = json.dumps({"result": result, "dnsConf": dns_conf_json_str}, ensure_ascii=False)
    return Response(byt, mimetype="application/json")


def check_and_save() -> str:
    from myddns.dns.index import run_once

    conf, _ = _config.get_config_cached()

    try:
        data = json.loads(request.get_data(as_text=True) or "")
        if not isinstance(data, dict):
            raise ValueError("invalid JSON")
    except Exception:  # noqa: BLE001
        return log_str("msg.json_parse_failed")

    username_new = (data.get("Username", "") or "").strip()
    password_new = data.get("Password", "") or ""

    if (data.get("Lang", "") or "").strip() != "":
        conf.lang = init_log_lang(data.get("Lang"))
    else:
        conf.lang = init_log_lang(conf.lang)

    conf.not_allow_wan_access = bool(data.get("NotAllowWanAccess"))
    conf.webhook_url = (data.get("WebhookURL", "") or "").strip()
    conf.webhook_request_body = (data.get("WebhookRequestBody", "") or "").strip()
    conf.webhook_headers = (data.get("WebhookHeaders", "") or "").strip()

    conf.username = username_new
    if password_new != "":
        try:
            hashed_pwd = conf.check_password(password_new)
        except ValueError as e:
            return str(e)
        conf.password = hashed_pwd

    if conf.username == "" or conf.password == "":
        return log_str("msg.username_password_required")

    dns_conf_from_js = data.get("DnsConf") or []
    dns_conf_array = []
    for k, v in enumerate(dns_conf_from_js):
        if not isinstance(v, dict):
            v = {}
        if _is_empty_conf(v):
            continue
        dns_conf = DnsConfig(name=v.get("Name", "") or "", ttl=v.get("TTL", "") or "")
        dns_conf.dns["name"] = v.get("DnsName", "") or ""
        dns_conf.dns["id"] = (v.get("DnsID", "") or "").strip()
        dns_conf.dns["secret"] = (v.get("DnsSecret", "") or "").strip()
        dns_conf.dns["ext_param"] = (v.get("DnsExtParam", "") or "").strip()

        ipv4_domains = v.get("Ipv4Domains", "") or ""
        ipv6_domains = v.get("Ipv6Domains", "") or ""
        if ipv4_domains == "" and ipv6_domains == "":
            log("msg.config_domain_missing", ordinal(k + 1, conf.lang))

        dns_conf.ipv4["enable"] = bool(v.get("Ipv4Enable"))
        dns_conf.ipv4["get_type"] = v.get("Ipv4GetType", "") or ""
        dns_conf.ipv4["url"] = (v.get("Ipv4Url", "") or "").strip()
        dns_conf.ipv4["net_interface"] = v.get("Ipv4NetInterface", "") or ""
        dns_conf.ipv4["cmd"] = (v.get("Ipv4Cmd", "") or "").strip()
        dns_conf.ipv4["domains"] = split_lines(ipv4_domains)

        dns_conf.ipv6["enable"] = bool(v.get("Ipv6Enable"))
        dns_conf.ipv6["get_type"] = v.get("Ipv6GetType", "") or ""
        dns_conf.ipv6["url"] = (v.get("Ipv6Url", "") or "").strip()
        dns_conf.ipv6["net_interface"] = v.get("Ipv6NetInterface", "") or ""
        dns_conf.ipv6["cmd"] = (v.get("Ipv6Cmd", "") or "").strip()
        dns_conf.ipv6["ipv6_reg"] = (v.get("Ipv6Reg", "") or "").strip()
        dns_conf.ipv6["domains"] = split_lines(ipv6_domains)
        dns_conf.http_interface = (v.get("HttpInterface", "") or "").strip()

        old_conf = conf.dns_conf[k] if k < len(conf.dns_conf) else None
        if old_conf is not None and not (v.get("DnsCreds") or {}):
            # Old request: fall back to the legacy mask restore
            id_hide, secret_hide = get_hide_id_secret(old_conf)
            if dns_conf.dns["id"] == id_hide:
                dns_conf.dns["id"] = old_conf.dns.get("id", "")
            if dns_conf.dns["secret"] == secret_hide:
                dns_conf.dns["secret"] = old_conf.dns.get("secret", "")

        # Old config may have no creds map, use its dns fields as the restore baseline
        old_creds = dict(getattr(old_conf, "creds", {}) or {}) if old_conf is not None else {}
        if old_conf is not None:
            old_provider = old_conf.dns.get("name", "")
            if old_provider and not old_creds.get(old_provider):
                old_creds[old_provider] = {
                    "id": old_conf.dns.get("id", "") or "",
                    "secret": old_conf.dns.get("secret", "") or "",
                    "extparam": old_conf.dns.get("ext_param", "") or "",
                }

        # Merge per provider: switching providers never overwrites each other's secrets
        merged_creds = merge_dns_creds(
            old_creds,
            v.get("DnsCreds") or {},
            dns_conf.dns.get("name", ""),
            {
                "id": dns_conf.dns["id"],
                "secret": dns_conf.dns["secret"],
                "extparam": dns_conf.dns["ext_param"],
            },
        )
        dns_conf.creds = merged_creds
        cur_creds = merged_creds.get(dns_conf.dns.get("name", "")) or {}
        dns_conf.dns["id"] = cur_creds.get("id", "") or ""
        dns_conf.dns["secret"] = cur_creds.get("secret", "") or ""
        dns_conf.dns["ext_param"] = cur_creds.get("extparam", "") or ""

        # Timestamps: keep created_at, keep updated_at when the content did not change
        now_str = _now_str()
        if old_conf is not None and _conf_signature(old_conf) == _conf_signature(dns_conf):
            dns_conf.created_at = getattr(old_conf, "created_at", "") or now_str
            dns_conf.updated_at = getattr(old_conf, "updated_at", "") or now_str
        else:
            dns_conf.created_at = (
                getattr(old_conf, "created_at", "") if old_conf is not None else ""
            ) or now_str
            dns_conf.updated_at = now_str

        dns_conf_array.append(dns_conf)
    old_providers = [c.dns.get("name", "") for c in conf.dns_conf]
    conf.dns_conf = dns_conf_array

    # statistics: provider switches + admin audit
    from myddns.util import stats
    for idx, dc in enumerate(dns_conf_array):
        old = old_providers[idx] if idx < len(old_providers) else ""
        new = dc.dns.get("name", "")
        if old and new and old != new:
            stats.record_switch(old, new, conf.username)
    stats.record_audit("audit.save_config", conf.username, request.remote_addr or "",
                       "%d configs" % len(dns_conf_array))

    # save to user directory
    err = conf.save_config()

    # run once
    force_compare.value = True
    threading.Thread(target=run_once, daemon=True).start()

    if err is not None:
        return str(err)
    return "ok"