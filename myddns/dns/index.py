"""index DNS provider — provider registry + RunOnce / RunTimer."""

import time

from myddns.config import config as _config
from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.config.webhook import exec_webhook
from myddns.util import messages, stats, updatelog
from myddns.util.ip_cache import IpCache, force_compare

from myddns.dns.alidns import Alidns, ALIDNS_ENDPOINT
from myddns.dns.aliesa import Aliesa, ALIESA_ENDPOINT
from myddns.dns.baidu import BaiduCloud, BAIDU_ENDPOINT
from myddns.dns.cloudflare import Cloudflare, ZONES_API
from myddns.dns.dnspod import Dnspod, RECORD_LIST_API
from myddns.dns.huawei import Huaweicloud, HUAWEICLOUD_ENDPOINT
from myddns.dns.namecheap import NameCheap, NAMECHEAP_ENDPOINT
from myddns.dns.namesilo import NameSilo, NAMESILO_LIST_RECORD_ENDPOINT
from myddns.dns.porkbun import Porkbun, PORKBUN_ENDPOINT
from myddns.dns.tencent_cloud import TencentCloud, TENCENT_CLOUD_ENDPOINT
from myddns.dns.dynadot import Dynadot, DYNADOT_ENDPOINT
from myddns.dns.dynv6 import Dynv6, DYNV6_ENDPOINT
from myddns.dns.gcore import Gcore, GCORE_API_ENDPOINT
from myddns.dns.edgeone import EdgeOne, EDGEONE_ENDPOINT
from myddns.dns.cloudns import ClouDNS, CLOUDNS_ENDPOINT
from myddns.dns.desec import DeSEC, DESEC_ENDPOINT
from myddns.dns.traffic_route import TrafficRoute
from myddns.dns.dnsla import Dnsla
from myddns.dns.callback import Callback
from myddns.dns.godaddy import GoDaddyDNS
from myddns.dns.vercel import Vercel
from myddns.dns.spaceship import Spaceship
from myddns.dns.nowcn import Nowcn
from myddns.dns.eranet import Eranet
from myddns.dns.tnethk import Tnethk
from myddns.dns.name_com import NameCom

ADDRESSES = [
    ALIDNS_ENDPOINT,
    ALIESA_ENDPOINT,
    BAIDU_ENDPOINT,
    ZONES_API,
    RECORD_LIST_API,
    HUAWEICLOUD_ENDPOINT,
    NAMECHEAP_ENDPOINT,
    NAMESILO_LIST_RECORD_ENDPOINT,
    PORKBUN_ENDPOINT,
    TENCENT_CLOUD_ENDPOINT,
    DYNADOT_ENDPOINT,
    DYNV6_ENDPOINT,
    GCORE_API_ENDPOINT,
    EDGEONE_ENDPOINT,
    CLOUDNS_ENDPOINT,
    DESEC_ENDPOINT,
]

_PROVIDERS = {
    "alidns": Alidns,
    "aliesa": Aliesa,
    "tencentcloud": TencentCloud,
    "trafficroute": TrafficRoute,
    "dnspod": Dnspod,
    "dnsla": Dnsla,
    "cloudflare": Cloudflare,
    "huaweicloud": Huaweicloud,
    "callback": Callback,
    "baiducloud": BaiduCloud,
    "porkbun": Porkbun,
    "godaddy": GoDaddyDNS,
    "namecheap": NameCheap,
    "namesilo": NameSilo,
    "vercel": Vercel,
    "dynadot": Dynadot,
    "dynv6": Dynv6,
    "spaceship": Spaceship,
    "nowcn": Nowcn,
    "eranet": Eranet,
    "tnethk": Tnethk,
    "gcore": Gcore,
    "edgeone": EdgeOne,
    "name_com": NameCom,
    "cloudns": ClouDNS,
    "desec": DeSEC,
}

# list of [IpCache, IpCache] per dns config
ipcache = []


def run_timer(delay: float):
    """RunOnce loop with delay seconds between runs."""
    while True:
        run_once()
        time.sleep(delay)


def _record_updates(index, conf_name, provider_name, domains, elapsed, lines):
    """Record every domain of this run and leave one summary line in the log."""
    detail = "\n".join([line for line in lines if line][-4:])
    counts = {"success": 0, "failed": 0, "nothing": 0}
    for family, record_type, addr, dlist in (
        ("ipv4", "A", domains.ipv4_addr, domains.ipv4_domains),
        ("ipv6", "AAAA", domains.ipv6_addr, domains.ipv6_domains),
    ):
        for d in dlist:
            status = d.update_status or UPDATED_NOTHING
            if status == UPDATED_SUCCESS:
                code = "success"
            elif status == UPDATED_FAILED:
                code = "failed"
            else:
                code = "nothing"
            counts[code] += 1
            updatelog.record(
                config_index=index,
                config=conf_name,
                provider=provider_name,
                family=family,
                record_type=record_type,
                domain=d.string(),
                ip=addr or "",
                status=status,
                status_code=code,
                duration_ms=elapsed,
                detail=detail,
            )

    messages.log("msg.update_summary_run",
                 index + 1, conf_name, provider_name or "-",
                 domains.ipv4_addr or "-", domains.ipv6_addr or "-",
                 counts["success"], counts["failed"], counts["nothing"], elapsed)


def run_once():
    global ipcache
    conf, err = _config.get_config_cached()
    if err is not None:
        return
    if force_compare.value or len(ipcache) != len(conf.dns_conf):
        ipcache = [[IpCache(), IpCache()] for _ in conf.dns_conf]

    for i, dc in enumerate(conf.dns_conf):
        provider_name = dc.dns.get("name", "")
        conf_name = dc.name or ("%d - %s" % (i + 1, provider_name or "unknown"))
        provider_cls = _PROVIDERS.get(provider_name, Alidns)
        dns_selected = provider_cls()

        domains = None
        v4_status = ""
        v6_status = ""
        run_err = ""
        started = time.time()
        messages.capture_start()
        try:
            dns_selected.init(dc, ipcache[i][0], ipcache[i][1])
            domains = dns_selected.add_update_domain_records()
            # webhook
            v4_status, v6_status = exec_webhook(domains, conf)
        except Exception as e:  # noqa: BLE001
            run_err = str(e)
        finally:
            elapsed = int((time.time() - started) * 1000)
            lines = messages.capture_take()

        if domains is None:
            # Whole run failed: keep one record so the failure is traceable
            updatelog.record(
                config_index=i, config=conf_name, provider=provider_name,
                family="", record_type="", domain="", ip="",
                status=UPDATED_FAILED, status_code="failed",
                duration_ms=elapsed, detail=run_err or "\n".join(lines[-4:]),
            )
            if run_err:
                messages.log("msg.update_run_failed", conf_name, provider_name or "-", run_err)
            continue

        # reset single cache on failure
        if v4_status == UPDATED_FAILED:
            ipcache[i][0] = IpCache()
        if v6_status == UPDATED_FAILED:
            ipcache[i][1] = IpCache()

        _record_updates(i, conf_name, provider_name, domains, elapsed, lines)

        # statistics: probe event per run
        success = failed = nothing = 0
        for d in list(domains.ipv4_domains) + list(domains.ipv6_domains):
            if d.update_status == UPDATED_SUCCESS:
                success += 1
            elif d.update_status == UPDATED_FAILED:
                failed += 1
            else:
                nothing += 1
        stats.record_probe(provider_name, domains.ipv4_addr, domains.ipv6_addr,
                           success, failed, nothing)

    force_compare.value = False
