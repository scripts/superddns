"""tnethk DNS provider."""

from myddns.dns.nowcn import NowcnFamily


class Tnethk(NowcnFamily):
    base_url = "https://www.tnet.hk"
    diagnostics = True