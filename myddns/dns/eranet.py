"""eranet DNS provider."""

from myddns.dns.nowcn import NowcnFamily


class Eranet(NowcnFamily):
    base_url = "https://www.eranet.com"
    diagnostics = False