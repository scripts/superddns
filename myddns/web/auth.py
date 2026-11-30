"""auth web handlers."""

import functools
import hmac
import time
from urllib.parse import urlsplit

from flask import redirect, request

from myddns.config import config as _config
from myddns.util.messages import log
from myddns.util.net import get_request_ip_str, is_private_network
from myddns.web import basic


def _ip_str() -> str:
    return get_request_ip_str(request.headers, request.remote_addr or "")


_UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _same_origin_ok() -> bool:
    """Block cross-site state changes: a browser POST must come from this host.

    Non-browser clients that send no Origin/Referer still pass; they must already
    hold the session cookie and embed a JSON body.
    """
    src = request.headers.get("Origin") or request.headers.get("Referer") or ""
    if not src:
        return True
    try:
        host = urlsplit(src).netloc
    except ValueError:
        return False
    return bool(host) and host.lower() == (request.host or "").lower()


def auth(f):
    """Verify token cookie; redirect to ./login otherwise."""
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        cookie_in_web = request.cookies.get(basic.COOKIE_NAME)
        if cookie_in_web is None:
            return redirect("./login", code=307)

        conf, _ = _config.get_config_cached()

        # forbid WAN access
        if conf.not_allow_wan_access:
            if not is_private_network(request.remote_addr or ""):
                log("msg.wan_blocked", _ip_str())
                return "", 403

        # cross-site request forgery guard for state changing calls
        if request.method in _UNSAFE_METHODS and not _same_origin_ok():
            log("msg.csrf_blocked", _ip_str())
            return "", 403

        # verify token
        expected = basic.cookie_in_system["value"]
        if expected and \
                hmac.compare_digest(expected, cookie_in_web or "") and \
                basic.cookie_in_system["expires"] > time.time():
            return f(*args, **kwargs)

        return redirect("./login", code=307)
    return wrapper


def auth_assert(f):
    """Protect static files from WAN access."""
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        conf, err = _config.get_config_cached()

        # empty config + running > 3h: forbid WAN access
        if err is not None and time.time() - basic.start_time > 3 * 3600 \
                and not is_private_network(request.remote_addr or ""):
            log("msg.empty_config_wan_block", _ip_str())
            return "", 403

        if conf.not_allow_wan_access:
            if not is_private_network(request.remote_addr or ""):
                log("msg.wan_blocked", _ip_str())
                return "", 403

        return f(*args, **kwargs)
    return wrapper