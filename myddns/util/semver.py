"""version utilities."""

import re

from myddns.util.messages import log

_version_re = re.compile(
    r"v?([0-9|x|X|\*]+)(\.[0-9|x|X|\*]+)?(\.[0-9|x|X|\*]+)?"
    r"(-([0-9A-Za-z\-~]+(\.[0-9A-Za-z\-~]+)*))?"
    r"(\+([0-9A-Za-z\-~]+(\.[0-9A-Za-z\-~]+)*))?"
)


class InvalidVersionError(Exception):
    pass


class Version:
    __slots__ = ("major", "minor", "patch", "pre_release", "build_metadata", "original")

    def __init__(self, v: str):
        self.original = v
        self.major = self.minor = self.patch = 0
        self.pre_release = ""
        self.build_metadata = ""
        self._parse(v)

    def _parse(self, v: str):
        if v == "":
            raise InvalidVersionError("Version string empty")
        m = _version_re.fullmatch(v)
        if not m:
            raise InvalidVersionError(f"Malformed version: {v}")
        try:
            self.major = int(m.group(1))
            if m.group(2):
                self.minor = int(m.group(2)[1:])
            if m.group(3):
                self.patch = int(m.group(3)[1:])
        except ValueError:
            raise InvalidVersionError(f"Malformed version: {v}") from None
        self.pre_release = m.group(5) or ""
        self.build_metadata = m.group(7) or ""

    def string(self) -> str:
        s = f"{self.major}.{self.minor}.{self.patch}"
        if self.pre_release:
            s += "-" + self.pre_release
        if self.build_metadata:
            s += "+" + self.build_metadata
        return s

    def __str__(self):
        return self.string()

    def compare(self, other: "Version") -> int:
        if self.major != other.major:
            return -1 if self.major < other.major else 1
        if self.minor != other.minor:
            return -1 if self.minor < other.minor else 1
        if self.patch != other.patch:
            return -1 if self.patch < other.patch else 1
        return _compare_pre_release(self.pre_release, other.pre_release)

    def greater_than_or_equal(self, other: "Version") -> bool:
        return self.compare(other) >= 0


def _compare_pre_release(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return 1
    if not b:
        return -1
    aparts = a.split(".")
    bparts = b.split(".")
    for i in range(max(len(aparts), len(bparts))):
        if i >= len(aparts):
            return -1
        if i >= len(bparts):
            return 1
        r = _compare_pre_release_part(aparts[i], bparts[i])
        if r != 0:
            return r
    return 0


def _compare_pre_release_part(a: str, b: str) -> int:
    if a == b:
        return 0
    an = a.isdigit()
    bn = b.isdigit()
    if an and bn:
        ai, bi = int(a), int(b)
        return -1 if ai < bi else (1 if ai > bi else 0)
    if an:
        return -1
    if bn:
        return 1
    return -1 if a < b else 1


def new_version(v: str) -> Version:
    return Version(v)


def compare_pre_release(pa: str, pb: str) -> int:
    return _compare_pre_release(pa, pb)