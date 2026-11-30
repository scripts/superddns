"""huawei_signer utilities (HWS API Gateway Signature)."""

import hashlib
import hmac
from datetime import datetime, timezone
from urllib.parse import urlsplit

from myddns.util.aliyun_signer import UrlValues
from myddns.util.escape import escape

BASIC_DATE_FORMAT = "%Y%m%dT%H%M%SZ"
ALGORITHM = "SDK-HMAC-SHA256"
HEADER_X_DATE = "X-Sdk-Date"
HEADER_AUTHORIZATION = "Authorization"
HEADER_CONTENT_SHA256 = "X-Sdk-Content-Sha256"


def _canonical_uri(path: str) -> str:
    patterns = path.split("/")
    urlpath = "/".join(escape(v) for v in patterns)
    if not urlpath or not urlpath.endswith("/"):
        urlpath += "/"
    return urlpath


def _canonical_query_string(query: UrlValues) -> str:
    a = []
    for key in sorted(query.keys()):
        k = escape(key)
        for v in sorted(query.values(key)):
            a.append(f"{k}={escape(v)}")
    return "&".join(a)


def _canonical_headers(headers: dict, signed_headers: list, host: str) -> str:
    lower = {}
    for k, v in headers.items():
        lower.setdefault(k.lower(), []).append(v)
    a = []
    for key in signed_headers:
        value = lower.get(key, [])
        if key.lower() == "host":
            value = [host]
        for v in sorted(value):
            a.append(key + ":" + str(v).strip())
    return "\n".join(a) + "\n"


def sign_request(key: str, secret: str, method: str, url: str, query: UrlValues,
                 headers: dict, body: bytes):
    """Sign in place. Returns (url_with_canonical_query, headers)."""
    parsed = urlsplit(url)
    host = parsed.netloc
    t = datetime.now(timezone.utc)
    headers[HEADER_X_DATE] = t.strftime(BASIC_DATE_FORMAT)

    signed_headers = sorted(k.lower() for k in headers.keys())
    hexencode = headers.get(HEADER_CONTENT_SHA256) or hashlib.sha256(body or b"").hexdigest()
    canonical_query = _canonical_query_string(query)
    canonical_request = "%s\n%s\n%s\n%s\n%s\n%s" % (
        method,
        _canonical_uri(parsed.path),
        canonical_query,
        _canonical_headers(headers, signed_headers, host),
        ";".join(signed_headers),
        hexencode,
    )
    string_to_sign = "%s\n%s\n%s" % (
        ALGORITHM, t.strftime(BASIC_DATE_FORMAT),
        hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
    )
    signature = hmac.new(secret.encode("utf-8"), string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    headers[HEADER_AUTHORIZATION] = "%s Access=%s, SignedHeaders=%s, Signature=%s" % (
        ALGORITHM, key, ";".join(signed_headers), signature)

    base = url.split("?")[0]
    return (base + "?" + canonical_query if canonical_query else base), headers