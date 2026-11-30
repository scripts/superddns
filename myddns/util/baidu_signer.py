"""baidu_signer utilities (BCE auth v1, host-only signing)."""

import hashlib
import hmac
from datetime import datetime, timezone
from urllib.parse import urlsplit

from myddns.util.escape import escape

BAIDU_DATE_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
EXPIRATION_PERIOD = "1800"


def hmac_sha256_hex(secret: str, message: str) -> str:
    return hmac.new(secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).hexdigest()


def baidu_canonical_uri(path: str) -> str:
    patterns = path.split("/")
    urlpath = "/".join(escape(v) for v in patterns)
    if not urlpath or not urlpath.endswith("/"):
        urlpath += "/"
    return urlpath[:-1]


def baidu_signer(access_key_id: str, access_secret: str, method: str, url: str, headers: dict):
    auth_string_prefix = "bce-auth-v1/" + access_key_id + "/" + \
        datetime.now(timezone.utc).strftime(BAIDU_DATE_FORMAT) + "/" + EXPIRATION_PERIOD
    canonical_url = baidu_canonical_uri(urlsplit(url).path)
    canonical_req = "%s\n%s\n%s\n%s" % (method, canonical_url, "", "host:bcd.baidubce.com")
    signing_key = hmac_sha256_hex(access_secret, auth_string_prefix)
    signature = hmac_sha256_hex(signing_key, canonical_req)
    headers["Authorization"] = auth_string_prefix + "/host/" + signature
    return headers