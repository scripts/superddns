"""bcrypt utilities."""

import bcrypt as _bcrypt


def hash_password(password: str) -> str:
    """bcrypt with default cost (10), same as Go bcrypt.DefaultCost."""
    return _bcrypt.hashpw(password.encode("utf-8"), _bcrypt.gensalt(rounds=10)).decode("ascii")


def password_ok(hashed_password: str, password: str) -> bool:
    try:
        return _bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def is_hashed_password(password: str) -> bool:
    """Equivalent of bcrypt.Cost() succeeding — validates bcrypt hash format."""
    if not password:
        return False
    try:
        p = password.encode("utf-8")
    except (UnicodeEncodeError, AttributeError):
        return False
    # bcrypt format: $2a$ / $2b$ / $2y$ + 2-digit cost + '$' + 53 chars = 60 total
    if len(p) != 60:
        return False
    if p[:3] not in (b"$2a", b"$2b", b"$2y") or p[3:4] != b"$" or p[6:7] != b"$":
        return False
    try:
        cost = int(p[4:6])
    except ValueError:
        return False
    if cost < 4 or cost > 31:
        return False
    return True