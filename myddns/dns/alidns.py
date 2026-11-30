"""alidns DNS provider."""

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.aliyun_signer import aliyun_signer
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log

ALIDNS_ENDPOINT = "https://alidns.aliyuncs.com/"


class Alidns(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        for domain in domains:
            params = domain.get_custom_params()
            params.set("Action", "DescribeSubDomainRecords")
            params.set("DomainName", domain.domain_name)
            params.set("SubDomain", domain.get_full_domain())
            params.set("Type", record_type)
            data, err = self._request(params)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            total_count = int(data.get("TotalCount", 0) or 0)
            records = ((data.get("DomainRecords") or {}).get("Record")) or []
            if total_count > 0:
                record_selected = records[0]
                if params.has("RecordId"):
                    for r in records:
                        if r.get("RecordId") == params.get("RecordId"):
                            record_selected = r
                self._modify(record_selected, domain, record_type, ip_addr)
            else:
                self._create(domain, record_type, ip_addr)

    def _create(self, domain, record_type: str, ip_addr: str):
        params = domain.get_custom_params()
        params.set("Action", "AddDomainRecord")
        params.set("DomainName", domain.domain_name)
        params.set("RR", domain.get_sub_domain())
        params.set("Type", record_type)
        params.set("Value", ip_addr)
        params.set("TTL", self.ttl)
        result, err = self._request(params)
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        if result and result.get("RecordId"):
            log("msg.add_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.add_domain_failed", domain, "msg.alidns_record_id_empty")
            domain.update_status = UPDATED_FAILED

    def _modify(self, record_selected: dict, domain, record_type: str, ip_addr: str):
        if record_selected.get("Value") == ip_addr:
            log("msg.ip_unchanged", ip_addr, domain)
            return
        params = domain.get_custom_params()
        params.set("Action", "UpdateDomainRecord")
        params.set("RR", domain.get_sub_domain())
        params.set("RecordId", record_selected.get("RecordId", ""))
        params.set("Type", record_type)
        params.set("Value", ip_addr)
        params.set("TTL", self.ttl)
        result, err = self._request(params)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        if result and result.get("RecordId"):
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.update_domain_failed", domain, "msg.alidns_record_id_empty")
            domain.update_status = UPDATED_FAILED

    def _request(self, params):
        method = "GET"
        aliyun_signer(self.dns.get("id", ""), self.dns.get("secret", ""), params, method, "2015-01-09")
        try:
            resp = self.http_client.get(ALIDNS_ENDPOINT + "?" + params.encode())
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)