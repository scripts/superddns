"""domains tests."""

import pytest

from myddns.config.domains import Domain, check_parse_domains


@pytest.mark.parametrize("domain,expected", [
    ("", ""),
    ("😺.com", "xn--138h.com"),
    ("ÖBB.at", "xn--bb-eka.at"),
    ("xn--138h.com", "xn--138h.com"),
    ("s3--s4.com", "s3--s4.com"),
    ("℀.com", "a/c.com"),
    ("englishﻋﺮﺑﻲ.com", "xn--english-gqjzfwd1j.com"),
    ("a\u200cb.com", "xn--ab-j1t.com"),
    ("xn--:D.xn--.😺.com", "xn--:d..xn--138h.com"),
])
def test_to_ascii(domain, expected):
    d = Domain()
    d.domain_name = domain
    assert d.to_ascii() == expected


def test_parse_domain_arr():
    domains = [
        "mydomain.com", "test.mydomain.com", "test2.test.mydomain.com",
        "mydomain.com.mydomain.com", "mydomain.com.cn",
        "test.mydomain.com.cn", "test:mydomain.com.cn",
        "test.mydomain.com?Line=oversea&RecordId=123",
        "test.mydomain.com.cn?Line=oversea&RecordId=123",
        "test2:test.mydomain.com?Line=oversea&RecordId=123",
    ]
    expected = [
        ("mydomain.com", "", ""),
        ("mydomain.com", "test", ""),
        ("mydomain.com", "test2.test", ""),
        ("mydomain.com", "mydomain.com", ""),
        ("mydomain.com.cn", "", ""),
        ("mydomain.com.cn", "test", ""),
        ("mydomain.com.cn", "test", ""),
        ("mydomain.com", "test", "Line=oversea&RecordId=123"),
        ("mydomain.com.cn", "test", "Line=oversea&RecordId=123"),
        ("test.mydomain.com", "test2", "Line=oversea&RecordId=123"),
    ]
    parsed = check_parse_domains(domains)
    assert len(parsed) == len(expected)
    for p, (dn, sd, cp) in zip(parsed, expected):
        assert (p.domain_name, p.sub_domain, p.custom_params) == (dn, sd, cp)