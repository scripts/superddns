"""net_resolver tests (requires network access)."""

import pytest

from myddns.util import net_resolver

TEST_DNS = "1.1.1.1"
TEST_URL = "https://cloudflare.com"


def test_set_dns():
    net_resolver.set_dns(TEST_DNS)
    assert net_resolver.get_custom_dns() is not None


def test_lookup_host_valid():
    net_resolver.lookup_host(TEST_URL)  # should not raise


def test_lookup_host_invalid():
    with pytest.raises(Exception):
        net_resolver.lookup_host("invalidurl")


def test_lookup_host_after_set_dns():
    net_resolver.set_dns(TEST_DNS)
    net_resolver.lookup_host(TEST_URL)  # should not raise