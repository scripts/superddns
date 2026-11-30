"""Credential encryption at rest (AES-256-GCM).

The key comes from MYDDNS_SECRET_KEY when set, otherwise from a 0600 key file
next to the config file (myddns_secret.key). Values are stored as
``enc:v1:<base64 nonce+ciphertext>``; legacy plaintext values are read as-is.
"""

import base64
import hashlib
import os
import threading

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from myddns.util.messages import log
from myddns.util.user import get_config_file_path

ENC_PREFIX = "enc:v1:"
KEY_ENV = "MYDDNS_SECRET_KEY"
KEY_FILE_NAME = "myddns_secret.key"

_lock = threading.Lock()
_cached_key = None


class CryptoError(Exception):
    """Raised when a stored value cannot be decrypted."""


def _derive(raw: bytes) -> bytes:
    if len(raw) == 32:
        return raw
    if len(raw) == 64:
        try:
            return bytes.fromhex(raw.decode("ascii"))
        except (ValueError, UnicodeDecodeError):
            pass
    return hashlib.sha256(raw).digest()


def key_file_path() -> str:
    base = os.path.dirname(os.path.abspath(get_config_file_path())) or "."
    return os.path.join(base, KEY_FILE_NAME)


def _read_key_file(path: str) -> bytes:
    with open(path, "rb") as f:
        return _derive(f.read().strip())


def _write_key_file(path: str, key: bytes) -> None:
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(key.hex().encode("ascii"))
    os.replace(tmp, path)
    if os.name != "nt":
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass


def load_key(create: bool = False):
    """Return the 32-byte AES key, or None when create=False and no key exists."""
    global _cached_key
    if _cached_key is not None:
        return _cached_key
    with _lock:
        if _cached_key is not None:
            return _cached_key
        env = (os.environ.get(KEY_ENV) or "").strip()
        if env:
            _cached_key = _derive(env.encode("utf-8"))
            return _cached_key
        path = key_file_path()
        if os.path.exists(path):
            _cached_key = _read_key_file(path)
            return _cached_key
        if not create:
            log("msg.crypto_key_missing", path)
            return None
        key = os.urandom(32)
        _write_key_file(path, key)
        _cached_key = key
        log("msg.crypto_key_generated", path)
        return key


def is_encrypted(value) -> bool:
    return isinstance(value, str) and value.startswith(ENC_PREFIX)


def encrypt_str(value, field: str = ""):
    if not isinstance(value, str) or not value or is_encrypted(value):
        return value
    key = load_key(create=True)
    nonce = os.urandom(12)
    cipher = AESGCM(key).encrypt(nonce, value.encode("utf-8"), None)
    return ENC_PREFIX + base64.b64encode(nonce + cipher).decode("ascii")


def decrypt_str(value, field: str = ""):
    if not isinstance(value, str) or not is_encrypted(value):
        return value
    key = load_key(create=False)
    if key is None:
        raise CryptoError("missing key for " + (field or "value"))
    raw = base64.b64decode(value[len(ENC_PREFIX):])
    try:
        return AESGCM(key).decrypt(raw[:12], raw[12:], None).decode("utf-8")
    except Exception as e:  # noqa: BLE001
        raise CryptoError(f"{field or 'value'}: {e}") from e


def open_str(value, field: str = ""):
    """Decrypt, but never crash the loader: keep ciphertext and log on failure."""
    try:
        return decrypt_str(value, field)
    except CryptoError as e:
        log("msg.crypto_decrypt_failed", field or "value", str(e))
        return value


def seal_config(d: dict) -> dict:
    """Encrypt sensitive values in a config mapping before writing to disk."""
    for item in (d.get("dnsconf") or []):
        if not isinstance(item, dict):
            continue
        dns = item.get("dns") or {}
        if not isinstance(dns, dict):
            continue
        for k in ("id", "secret", "extparam"):
            if dns.get(k):
                dns[k] = encrypt_str(dns[k], "dns." + k)
        creds = dns.get("creds") or {}
        if isinstance(creds, dict):
            for provider, cred in creds.items():
                if not isinstance(cred, dict):
                    continue
                for k in ("id", "secret", "extparam"):
                    if cred.get(k):
                        cred[k] = encrypt_str(cred[k], f"dns.creds.{provider}.{k}")
    for k in ("webhookurl", "webhookrequestbody", "webhookheaders"):
        if d.get(k):
            d[k] = encrypt_str(d[k], k)
    return d
