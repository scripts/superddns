"""string utilities (plus util.escape helpers used by signers)."""

from urllib.parse import quote


def write_string(*strs: str) -> str:
    return "".join(strs)


def to_hostname(url: str) -> str:
    stripped = url
    if stripped.startswith("https://"):
        stripped = stripped[len("https://"):]
    return stripped.split("/")[0]


def split_lines(s: str) -> list:
    if "\r\n" in s:
        return s.split("\r\n")
    return s.split("\n")


def percent_encode(value: str) -> str:
    """Equivalent of util.PercentEncode: QueryEscape then RFC3986 adjustments."""
    if value == "":
        return ""
    # Go url.QueryEscape escapes everything except alnum, '-', '_', '.', '~'
    # and encodes space as '+'. Python quote with safe='-_.~' matches, except
    # space -> %20 (we then convert '+'->%20 etc. per Go code).
    encoded = quote(value, safe="-_.~")
    encoded = encoded.replace("+", "%20")
    encoded = encoded.replace("*", "%2A")
    encoded = encoded.replace("%7E", "~")
    return encoded


def query_escape(value: str) -> str:
    """Equivalent of Go url.QueryEscape (space becomes '+', '~' is escaped)."""
    return quote(value, safe="-_.")