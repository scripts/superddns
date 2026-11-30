"""login web handlers."""

import json
import os
import threading
import time
from urllib.parse import urlparse

from flask import Response, redirect, request

from myddns.config import config as _config
from myddns.util import stats
from myddns.util.bcrypt_util import password_ok
from myddns.util.messages import init_log_lang, log, log_str
from myddns.util.net import get_request_ip_str, is_private_network
from myddns.util.token import generate_token
from myddns.web import basic
from myddns.web.basic import return_error, return_ok
from myddns.web.template_render import render

_TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "login.html")

_lock = threading.Lock()
_failed_times = 0
_unlock_timer = None


def _ip_str() -> str:
    return get_request_ip_str(request.headers, request.remote_addr or "")


def login():
    try:
        with open(_TEMPLATE_PATH, encoding="utf-8") as f:
            tmpl = f.read()
    except OSError as e:
        print("Error happened..")
        print(e)
        return ""
    conf, _ = _config.get_config_cached()
    ctx = {
        "EmptyUser": conf.username == "" and conf.password == "",
        "Lang": conf.lang,
    }
    return Response(render(tmpl, ctx, js_fields=("Lang",)), mimetype="text/html")


def _login_unlock():
    global _failed_times, _unlock_timer
    _failed_times += 1
    if _unlock_timer is not None:
        _unlock_timer.cancel()

    def _reset():
        global _failed_times
        with _lock:
            _failed_times = 0

    _unlock_timer = threading.Timer(basic.LOGIN_FAIL_LOCK_DURATION, _reset)
    _unlock_timer.daemon = True
    _unlock_timer.start()


def login_func():
    global _failed_times, _unlock_timer
    conf, _ = _config.get_config_cached()
    init_log_lang(conf.lang)

    with _lock:
        if _failed_times >= 5:
            _login_unlock()
            stats.record_audit("audit.locked", username_hint(request), request.remote_addr or "",
                               "audit.too_many_failures")
            return return_error(log_str("msg.too_many_login_failures"))

    try:
        data = json.loads(request.get_data(as_text=True) or "")
        if not isinstance(data, dict):
            raise ValueError("invalid JSON")
    except Exception as e:  # noqa: BLE001
        return return_error(str(e))

    username = data.get("Username", "") or ""
    password = data.get("Password", "") or ""

    if username == "" or password == "":
        return return_error(log_str("msg.username_password_required"))

    # initialize username/password
    if conf.username == "" and conf.password == "":
        if time.time() - basic.start_time > basic.SAVE_LIMIT:
            deadline = time.strftime("%Y-%m-%d %H:%M:%S",
                                     time.localtime(basic.start_time + basic.SAVE_LIMIT))
            return return_error(log_str("msg.setup_deadline", deadline))

        conf.not_allow_wan_access = True
        try:
            u = urlparse(request.headers.get("referer", ""))
            host = u.netloc
            if not is_private_network(host):
                conf.not_allow_wan_access = False
        except Exception:  # noqa: BLE001
            pass

        conf.username = username
        try:
            hashed_pwd = conf.check_password(password)
        except ValueError as e:
            return return_error(str(e))
        conf.password = hashed_pwd
        conf.save_config()
        stats.record_audit("audit.init_account", username, request.remote_addr or "")

    # login
    if username == conf.username and password_ok(conf.password, password):
        with _lock:
            if _unlock_timer is not None:
                _unlock_timer.cancel()
                _unlock_timer = None
            _failed_times = 0

        # cookie expires in 1 day (30 days for LAN-only access)
        timeout_days = 1
        if conf.not_allow_wan_access:
            timeout_days = 30

        expires = time.time() + timeout_days * 86400
        basic.cookie_in_system = {"value": generate_token(username), "expires": expires}

        resp = return_ok(log_str("msg.login_success"), basic.cookie_in_system["value"])
        basic.set_cookie_header(resp, basic.cookie_in_system["value"], expires,
                                secure=request.is_secure)

        log("msg.login_ok_log", _ip_str())
        stats.record_audit("audit.login_success", username, request.remote_addr or "")
        return resp

    with _lock:
        _failed_times += 1
        locked = _failed_times >= 5
    if locked:
        _login_unlock()
    log("msg.bad_credentials_log", _ip_str())
    stats.record_audit("audit.login_failed", username, request.remote_addr or "", "audit.bad_credentials")
    return return_error(log_str("msg.bad_credentials"))


def username_hint(req) -> str:
    try:
        data = json.loads(req.get_data(as_text=True) or "")
        return (data.get("Username") or "") if isinstance(data, dict) else ""
    except Exception:  # noqa: BLE001
        return ""


def logout():
    stats.record_audit("audit.logout", "", request.remote_addr or "")
    basic.cookie_in_system = {"value": "", "expires": 0.0}
    resp = redirect("./login", code=302)
    basic.set_cookie_header(resp, "", 0.0, max_age=-1, secure=request.is_secure)
    return resp