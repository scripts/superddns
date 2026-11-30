"""aliyun_signer utilities.

Implements Aliyun RPC-style signature (HMAC-SHA1) and the UrlValues type
equivalent to Go net/url.Values with Encode() sorting semantics.
"""

import base64
import hashlib
import hmac
import time
from datetime import datetime, timezone
from urllib.parse import quote


class UrlValues:
    """Equivalent of Go url.Values (map[string][]string).

    encode() sorts keys and percent-encodes like Go Values.Encode
    (space -> '+', '~' -> %7E, '*' -> %2A, alnum -_. unescaped).
    """

    def __init__(self, initial=None):
        self._data = {}
        if initial:
            for k, v in dict(initial).items():
                if isinstance(v, (list, tuple)):
                    self._data[k] = list(v)
                else:
                    self._data[k] = [str(v)]

    def set(self, key: str, value):
        self._data[key] = [str(value)]

    def get(self, key: str) -> str:
        vals = self._data.get(key)
        return vals[0] if vals else ""

    def has(self, key: str) -> bool:
        return key in self._data

    def add(self, key: str, value):
        self._data.setdefault(key, []).append(str(value))

    def delete(self, key: str):
        self._data.pop(key, None)

    def values(self, key: str):
        return self._data.get(key, [])

    def keys(self):
        return self._data.keys()

    def items(self):
        return self._data.items()

    def copy(self) -> "UrlValues":
        c = UrlValues()
        for k, v in self._data.items():
            c._data[k] = list(v)
        return c

    @staticmethod
    def _escape(s: str) -> str:
        # Go url.QueryEscape
        return quote(s, safe="-_.")

    def encode(self) -> str:
        parts = []
        for key in sorted(self._data.keys()):
            ek = self._escape(key)
            for v in self._data[key]:
                parts.append(ek + "=" + self._escape(v))
        return "&".join(parts)

    def __len__(self):
        return len(self._data)

    def __bool__(self):
        return bool(self._data)


def parse_query(query: str) -> UrlValues:
    """Equivalent of url.ParseQuery (tolerant: skips malformed pairs)."""
    from urllib.parse import unquote_plus
    vals = UrlValues()
    for part in query.split("&"):
        if not part:
            continue
        if ";" in part:  # Go rejects semicolons; skip whole query on error
            continue
        if "=" in part:
            k, v = part.split("=", 1)
        else:
            k, v = part, ""
        try:
            k = unquote_plus(k)
            v = unquote_plus(v)
        except Exception:  # noqa: BLE001
            continue
        vals.add(k, v)
    return vals


def hmac_sign(sign_method: str, http_method: str, app_key_secret: str, vals: UrlValues) -> bytes:
    key = (app_key_secret + "&").encode("utf-8")
    digest = {"HMAC-SHA1": hashlib.sha1, "HMAC-SHA256": hashlib.sha256, "HMAC-MD5": hashlib.md5}.get(
        sign_method, hashlib.sha1
    )
    data = _make_data_to_sign(http_method, vals)
    return hmac.new(key, data, digest).digest()


def hmac_sign_to_b64(sign_method: str, http_method: str, app_key_secret: str, vals: UrlValues) -> str:
    return base64.b64encode(hmac_sign(sign_method, http_method, app_key_secret, vals)).decode("ascii")


def _special_url_encode(s: str) -> bytes:
    out = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "%" and s[i:i + 3] == "%7E":
            out.append("~")
            i += 3
            continue
        if ch in ("%", "*", "/", "&", "="):
            out.append("%%%02X" % ord(ch))
        elif ch == "+":
            out.append("%20")
        else:
            out.append(ch)
        i += 1
    return "".join(out).encode("utf-8")


def _make_data_to_sign(http_method: str, vals: UrlValues) -> bytes:
    return (
        http_method.encode("utf-8")
        + b"&"
        + _special_url_encode("/")
        + b"&"
        + _special_url_encode(vals.encode())
    )


def aliyun_signer(access_key_id: str, access_secret: str, params: UrlValues, http_method: str, api_version: str):
    params.set("SignatureMethod", "HMAC-SHA1")
    params.set("SignatureNonce", str(time.time_ns()))
    params.set("AccessKeyId", access_key_id)
    params.set("SignatureVersion", "1.0")
    params.set("Timestamp", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    params.set("Format", "JSON")
    params.set("Version", api_version)
    params.set("Signature", hmac_sign_to_b64("HMAC-SHA1", http_method, access_secret, params))