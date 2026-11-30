"""traffic_route_signer utilities (Volcengine DNS)."""

import hashlib
import hmac
from datetime import datetime, timezone

from myddns.util.aliyun_signer import UrlValues

VERSION = "2018-08-01"
SERVICE = "DNS"
REGION = "cn-north-1"
HOST = "open.volcengineapi.com"


def _hmac_sha256(key: bytes, content: str) -> bytes:
    return hmac.new(key, content.encode("utf-8"), hashlib.sha256).digest()


def _hash_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def traffic_route_signer(method: str, query: dict, header: dict, ak: str, sk: str,
                         action: str, body: bytes):
    """Returns (url, headers, body) for the signed request."""
    url_values = UrlValues()
    for k, v in (query or {}).items():
        if isinstance(v, (list, tuple)):
            for item in v:
                url_values.add(k, item)
        else:
            url_values.set(k, v)
    url_values.set("Action", action)
    url_values.set("Version", VERSION)
    raw_query = url_values.encode()
    url = "https://" + HOST + "/?" + raw_query

    now = datetime.now(timezone.utc)
    x_date = now.strftime("%Y%m%dT%H%M%SZ")
    short_x_date = x_date[:8]
    x_content_sha256 = _hash_sha256(body or b"")
    content_type = "application/json"

    signed_headers_str = ";".join(["content-type", "host", "x-content-sha256", "x-date"])
    canonical_request_str = "\n".join([
        method,
        "/",
        raw_query,
        "\n".join([
            "content-type:" + content_type,
            "host:" + HOST,
            "x-content-sha256:" + x_content_sha256,
            "x-date:" + x_date,
        ]),
        "",
        signed_headers_str,
        x_content_sha256,
    ])
    hashed_canonical_request = _hash_sha256(canonical_request_str.encode("utf-8"))
    credential_scope = "/".join([short_x_date, REGION, SERVICE, "request"])
    string_to_sign = "\n".join(["HMAC-SHA256", x_date, credential_scope, hashed_canonical_request])
    k_date = _hmac_sha256(sk.encode("utf-8"), short_x_date)
    k_region = _hmac_sha256(k_date, REGION)
    k_service = _hmac_sha256(k_region, SERVICE)
    k_signing = _hmac_sha256(k_service, "request")
    signature = _hmac_sha256(k_signing, string_to_sign).hex()
    authorization = "HMAC-SHA256 Credential=%s, SignedHeaders=%s, Signature=%s" % (
        ak + "/" + credential_scope, signed_headers_str, signature)

    headers = dict(header or {})
    headers["Host"] = HOST
    headers["Content-Type"] = content_type
    headers["X-Date"] = x_date
    headers["X-Content-Sha256"] = x_content_sha256
    headers["Authorization"] = authorization
    return url, headers, body