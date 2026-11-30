"""cloudflare tests (TestCloudflareModifyProxied)."""

import pytest

from myddns.config.domains import Domain
from myddns.dns.cloudflare import Cloudflare


@pytest.mark.parametrize("custom_params,record_ip,ip_addr,record_proxied,want_request,want_proxied", [
    # preserve proxy status without custom parameter
    ("", "192.0.2.1", "192.0.2.1", True, False, None),
    # preserve proxy status when IP changes
    ("", "192.0.2.1", "192.0.2.2", True, True, True),
    # sync explicitly disabled proxy status without IP changes
    ("proxied=false", "192.0.2.1", "192.0.2.1", True, True, False),
])
def test_cloudflare_modify_proxied(custom_params, record_ip, ip_addr, record_proxied,
                                   want_request, want_proxied):
    calls = []

    cf = Cloudflare()
    cf.ttl = 1
    cf.dns = {"name": "cloudflare", "id": "", "secret": "", "ext_param": ""}

    def fake_request(method, url, data):
        calls.append((method, url, data))
        return {"success": True}, None

    cf._request = fake_request

    domain = Domain()
    domain.domain_name = "example.com"
    domain.sub_domain = "test"
    domain.custom_params = custom_params

    cf._modify(
        [{"id": "record-id", "content": record_ip, "proxied": record_proxied}],
        "zone-id", domain, ip_addr)

    assert (len(calls) > 0) == want_request
    if want_request:
        assert calls[0][2]["proxied"] == want_proxied