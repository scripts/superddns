"""net tests."""

import pytest

from myddns.util.net import get_request_ip_str, is_private_network


@pytest.mark.parametrize("addr,expected", [
    ("127.0.0.1", True),
    ("127.0.0.1:9876", True),
    ("[::1]", True),
    ("[::1]:9876", True),
    ("192.168.1.18:9876", True),
    ("172.16.1.18:9876", True),
    ("10.1.1.18:9876", True),
    ("[fe80::1]:9876", True),
    ("[fd00::1]:9876", True),
    ("100.0.0.1", False),
    ("100.0.0.1:9876", False),
    ("[2409::1]", False),
    ("[2409::1]:9876", False),
    ("223.5.5.5:9876", False),
])
def test_is_private_network(addr, expected):
    assert is_private_network(addr) == expected


def test_get_request_ip_str():
    headers = {"X-Real-IP": "10.0.0.1", "X-Forwarded-For": "10.0.0.2"}
    assert get_request_ip_str(headers, "192.168.1.1") == \
        "Remote: 192.168.1.1 ,Real-IP: 10.0.0.1 ,Forwarded-For: 10.0.0.2"