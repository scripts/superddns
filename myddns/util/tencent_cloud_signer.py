"""tencent_cloud_signer utilities (TC3-HMAC-SHA256)."""

import hashlib
import hmac
import time
from datetime import datetime, timezone

DNSPOD = "dnspod"
EDGEONE = "teo"


def _sha256hex(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _hmac_sha256_raw(s: str, key: bytes) -> bytes:
    return hmac.new(key, s.encode("utf-8"), hashlib.sha256).digest()


def tencent_cloud_signer(secret_id: str, secret_key: str, headers: dict, action: str, payload: str, service: str):
    """Mutates headers dict with Authorization / Host / X-TC-Action / X-TC-Timestamp."""
    algorithm = "TC3-HMAC-SHA256"
    host = service + ".tencentcloudapi.com"
    timestamp = int(time.time())
    timestamp_str = str(timestamp)

    canonical_headers = (
        "content-type:application/json\nhost:" + host + "\nx-tc-action:" + action.lower() + "\n"
    )
    signed_headers = "content-type;host;x-tc-action"
    hashed_request_payload = _sha256hex(payload)
    canonical_request = (
        "POST\n/\n\n" + canonical_headers + "\n" + signed_headers + "\n" + hashed_request_payload
    )

    date = datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y-%m-%d")
    credential_scope = date + "/" + service + "/tc3_request"
    hashed_canonical_request = _sha256hex(canonical_request)
    string2sign = algorithm + "\n" + timestamp_str + "\n" + credential_scope + "\n" + hashed_canonical_request

    secret_date = _hmac_sha256_raw(date, ("TC3" + secret_key).encode("utf-8"))
    secret_service = _hmac_sha256_raw(service, secret_date)
    secret_signing = _hmac_sha256_raw("tc3_request", secret_service)
    signature = _hmac_sha256_raw(string2sign, secret_signing).hex()

    authorization = (
        algorithm + " Credential=" + secret_id + "/" + credential_scope
        + ", SignedHeaders=" + signed_headers + ", Signature=" + signature
    )

    headers["Authorization"] = authorization
    headers["Host"] = host
    headers["X-TC-Action"] = action
    headers["X-TC-Timestamp"] = timestamp_str