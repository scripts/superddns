"""ordinal utilities."""


def ordinal(x: int, lang: str) -> str:
    s = str(x)
    if lang == "zh":
        return s
    suffix = "th"
    m10 = x % 10
    m100 = x % 100
    if m10 == 1 and m100 != 11:
        suffix = "st"
    elif m10 == 2 and m100 != 12:
        suffix = "nd"
    elif m10 == 3 and m100 != 13:
        suffix = "rd"
    return s + suffix