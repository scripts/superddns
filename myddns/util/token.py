"""token utilities."""

import base64
import hashlib
import hmac
import secrets
import time


def generate_token(username: str) -> str:
    key = secrets.token_bytes(32)
    msg = f"{username}{int(time.time())}".encode("utf-8")
    h = hmac.new(key, msg, hashlib.sha256)
    return base64.b64encode(h.digest()).decode("ascii")