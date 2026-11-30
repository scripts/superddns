"""Shared web state + return_json port."""

import json
import time
from email.utils import formatdate

from flask import Response

COOKIE_NAME = "token"
VERSION_ENV = "MYDDNS_VERSION"

# service start time
start_time = time.time()

# save limit / login fail lock: 30 minutes
SAVE_LIMIT = 30 * 60
LOGIN_FAIL_LOCK_DURATION = 30 * 60

# only one cookie in system: {"value": str, "expires": float}
cookie_in_system = {"value": "", "expires": 0.0}


def set_cookie_header(resp: Response, value: str, expires: float, max_age: int = None,
                      secure: bool = False):
    parts = [f"{COOKIE_NAME}={value}", "Path=/",
             "Expires=" + formatdate(expires, usegmt=True), "HttpOnly", "SameSite=Lax"]
    if secure:
        parts.append("Secure")
    if max_age is not None:
        # Go http.Cookie: MaxAge < 0 means "delete now" -> Max-Age=0
        parts.append(f"Max-Age={max_age if max_age > 0 else 0}")
    resp.headers.add("Set-Cookie", "; ".join(parts))
    return resp


def return_error(msg: str) -> Response:
    body = json.dumps({"Code": 500, "Msg": msg, "Data": None}, ensure_ascii=False)
    return Response(body + "\n", mimetype="application/json")


def return_ok(msg: str, data) -> Response:
    body = json.dumps({"Code": 200, "Msg": msg, "Data": data}, ensure_ascii=False)
    return Response(body + "\n", mimetype="application/json")