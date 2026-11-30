"""Password entropy validation (strength scoring)."""

import math
import unicodedata


def get_base(password: str) -> float:
    base = 0.0
    has_lower = has_upper = has_digit = has_symbol = has_space = has_other = False
    for ch in password:
        if ch == " ":
            has_space = True
        elif "a" <= ch <= "z":
            has_lower = True
        elif "A" <= ch <= "Z":
            has_upper = True
        elif "0" <= ch <= "9":
            has_digit = True
        elif ord(ch) < 128:
            has_symbol = True
        else:
            has_other = True
    if has_lower:
        base += 26
    if has_upper:
        base += 26
    if has_digit:
        base += 10
    if has_symbol:
        base += 32
    if has_space:
        base += 1
    if has_other:
        base += 100  # rough unicode pool, same spirit as validator
    return base


def get_entropy(password: str) -> float:
    if not password:
        return 0.0
    base = get_base(password)
    if base <= 0:
        return 0.0
    return len(password) * math.log2(base)


def validate(password: str, min_entropy_bits: float):
    """Raises ValueError when password entropy below threshold."""
    entropy = get_entropy(password)
    if entropy < min_entropy_bits:
        raise ValueError(
            "Insecure password, try including more special characters, "
            "using uppercase letters, using numbers or using a longer password"
        )