"""logs web handlers, set_lang, webhookTest."""

import json

from flask import Response, request

from myddns.config import config as _config
from myddns.config.config import Config
from myddns.config.domains import UPDATED_SUCCESS, Domain, Domains
from myddns.config.webhook import exec_webhook
from myddns.util import stats
from myddns.util import updatelog
from myddns.util.bcrypt_util import password_ok
from myddns.util.messages import init_log_lang, log, log_str, mlogs
from myddns.web.basic import return_error, return_ok


def _webhook_target_ok(url: str) -> bool:
    """Only plain http(s) URLs with a host; admins may still test LAN endpoints."""
    try:
        from urllib.parse import urlsplit
        u = urlsplit(url)
    except ValueError:
        return False
    if u.scheme not in ("http", "https"):
        return False
    return bool(u.hostname)


def logs():
    body = json.dumps(mlogs.logs, ensure_ascii=False)
    return Response(body, mimetype="application/json")


def clear_log():
    conf, _ = _config.get_config_cached()
    mlogs.logs = []
    stats.record_audit("audit.clear_log", conf.username, request.remote_addr or "")
    return ""


def set_lang():
    conf, _ = _config.get_config_cached()
    try:
        data = json.loads(request.get_data(as_text=True) or "")
        if not isinstance(data, dict):
            raise ValueError("invalid JSON")
    except Exception:  # noqa: BLE001
        return return_error(log_str("msg.json_parse_failed"))

    lang = (data.get("Lang", "") or "").strip()
    if lang == "":
        lang = conf.lang

    conf.lang = init_log_lang(lang)
    err = conf.save_config()
    if err is not None:
        return return_error(str(err))

    byt = json.dumps({"result": "ok", "lang": conf.lang}, ensure_ascii=False)
    stats.record_audit("audit.set_lang", conf.username, request.remote_addr or "", conf.lang)
    return Response(byt, mimetype="application/json")


def webhook_test():
    try:
        data = json.loads(request.get_data(as_text=True) or "")
        if not isinstance(data, dict):
            raise ValueError("invalid JSON")
    except Exception:  # noqa: BLE001
        log("msg.json_parse_failed")
        return ""

    url = data.get("URL", "") or ""
    request_body = data.get("RequestBody", "") or ""
    headers = data.get("Headers", "") or ""

    if url == "":
        log("msg.webhook_url_required")
        return ""

    if not _webhook_target_ok(url):
        log("msg.webhook_url_invalid")
        return return_error(log_str("msg.webhook_url_invalid"))

    domain = Domain()
    domain.domain_name = "example.com"
    domain.sub_domain = "test"
    domain.update_status = UPDATED_SUCCESS
    domains_list = [domain]

    fake_domains = Domains()
    fake_domains.ipv4_addr = "127.0.0.1"
    fake_domains.ipv4_domains = domains_list
    fake_domains.ipv6_addr = "::1"
    fake_domains.ipv6_domains = domains_list

    fake_config = Config()
    fake_config.webhook_url = url
    fake_config.webhook_request_body = request_body
    fake_config.webhook_headers = headers

    exec_webhook(fake_domains, fake_config)
    conf, _ = _config.get_config_cached()
    stats.record_audit("audit.webhook_test", conf.username, request.remote_addr or "", url)
    return ""


def dashboard():
    import os
    path = os.path.join(os.path.dirname(__file__), "dashboard.html")
    with open(path, encoding="utf-8") as f:
        return Response(f.read(), mimetype="text/html")


def stats_json():
    return Response(json.dumps(stats.get_stats(), ensure_ascii=False),
                    mimetype="application/json")


def update_logs():
    limit = request.args.get("limit", "300")
    status_code = (request.args.get("status", "") or "").strip()
    provider = (request.args.get("provider", "") or "").strip()
    keyword = (request.args.get("q", "") or "").strip()
    changed_only = request.args.get("changed") == "1"
    items = updatelog.list_records(limit=limit, status_code=status_code,
                                   provider=provider, keyword=keyword,
                                   changed_only=changed_only)
    payload = {
        "total": updatelog.summary(),
        "providers": updatelog.providers(),
        "items": items,
    }
    return Response(json.dumps(payload, ensure_ascii=False), mimetype="application/json")


def clear_update_log():
    conf, _ = _config.get_config_cached()
    updatelog.clear()
    stats.record_audit("audit.clear_update_log", conf.username, request.remote_addr or "")
    return ""


def change_password():
    """Change the login password: verify the current password, independent of config save."""
    conf, err = _config.get_config_cached()
    if err is not None:
        return return_error(str(err))
    init_log_lang(conf.lang)

    try:
        data = json.loads(request.get_data(as_text=True) or "")
        if not isinstance(data, dict):
            raise ValueError("invalid JSON")
    except Exception:  # noqa: BLE001
        return return_error(log_str("msg.json_parse_failed"))

    old_password = data.get("OldPassword", "") or ""
    new_password = data.get("NewPassword", "") or ""

    if old_password == "" or new_password == "":
        return return_error(log_str("msg.username_password_required"))

    if not password_ok(conf.password, old_password):
        log("msg.change_password_failed_log", request.remote_addr or "")
        stats.record_audit("audit.change_password_failed", conf.username,
                           request.remote_addr or "", "audit.bad_old_password")
        return return_error(log_str("msg.current_password_incorrect"))

    if new_password == old_password:
        return return_error(log_str("msg.new_password_same"))

    try:
        hashed_pwd = conf.check_password(new_password)
    except ValueError as e:
        return return_error(str(e))

    old_hashed = conf.password
    conf.password = hashed_pwd
    err = conf.save_config()
    if err is not None:
        conf.password = old_hashed
        return return_error(str(err))

    log("msg.change_password_ok_log", request.remote_addr or "")
    stats.record_audit("audit.change_password", conf.username, request.remote_addr or "")
    return return_ok(log_str("msg.password_changed"), None)


def audit_logs():
    return Response(json.dumps(stats.get_audit_logs(), ensure_ascii=False),
                    mimetype="application/json")


def clear_audit_log():
    """Admin audit logs are a permanent trail and must not be cleared from the page."""
    conf, _ = _config.get_config_cached()
    log("msg.clear_audit_rejected_log", request.remote_addr or "")
    stats.record_audit("audit.clear_audit_blocked", conf.username, request.remote_addr or "")
    return log_str("msg.audit_clear_forbidden"), 403