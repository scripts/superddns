"""dynadot DNS provider."""

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log

DYNADOT_ENDPOINT = "https://www.dynadot.com/set_ddns"


class DynadotRecord:
    def __init__(self, domain_name, custom_params, domains, sub_domain_names):
        self.domain_name = domain_name
        self.custom_params = custom_params
        self.domains = domains
        self.sub_domain_names = sub_domain_names
        self.contain_root = False


def merge_domains(domains) -> list:
    records = []
    for domain in domains:
        record = None
        for r in records:
            if r.domain_name == domain.domain_name:
                record = r
                params = domain.get_custom_params()
                for key in params.keys():
                    record.custom_params.add(key, params.get(key))
                record.domains.append(domain)
                record.sub_domain_names.append(domain.get_sub_domain())
                break
        if record is None:
            record = DynadotRecord(domain.domain_name, domain.get_custom_params(),
                                   [domain], [domain.get_sub_domain()])
            records.append(record)
        if len(domain.sub_domain) == 0:
            record.contain_root = True
    return records


class Dynadot(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.last_ipv4 = ipv4cache.addr
        self.last_ipv6 = ipv6cache.addr
        self.init_common(dns_conf, ipv4cache, ipv6cache)

    def add_update_domain_records(self):
        self._add_or_update_domain_records("A")
        self._add_or_update_domain_records("AAAA")
        return self.domains

    def _add_or_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        if record_type == "A":
            if self.last_ipv4 == ip_addr:
                log("msg.ipv4_unchanged_skip", "dynadot")
                return
        else:
            if self.last_ipv6 == ip_addr:
                log("msg.ipv6_unchanged_skip", "dynadot")
                return
        records = merge_domains(domains)
        if len(records) != 1:
            log("msg.dynadot_single_domain")
            return
        for record in records:
            self._create_or_modify(record, record_type, ip_addr)

    def _create_or_modify(self, record: DynadotRecord, record_type: str, ip_addr: str):
        params = record.custom_params
        params.set("domain", record.domain_name)
        params.set("subDomain", ",".join(record.sub_domain_names))
        params.set("type", record_type)
        params.set("ip", ip_addr)
        params.set("pwd", self.dns.get("secret", ""))
        params.set("ttl", self.ttl)
        params.set("containRoot", "true" if record.contain_root else "false")
        data, err = self._request(params)
        for domain in record.domains:
            if err is not None:
                log("msg.update_domain_failed", domain, err)
                domain.update_status = UPDATED_FAILED
                return
            error_code = (data or {}).get("error_code", 0)
            if error_code != -1:
                log("msg.update_domain_ok", domain, ip_addr)
                domain.update_status = UPDATED_SUCCESS
            else:
                content = (data or {}).get("content") or []
                log("msg.update_domain_failed", domain, ",".join(str(c) for c in content))
                domain.update_status = UPDATED_FAILED

    def _request(self, params):
        try:
            resp = self.http_client.get(DYNADOT_ENDPOINT + "?" + params.encode())
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)