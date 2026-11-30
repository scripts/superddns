"""baidu DNS provider."""

import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.baidu_signer import baidu_signer
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log

BAIDU_ENDPOINT = "https://bcd.baidubce.com"


class BaiduCloud(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        try:
            self.ttl = int(dns_conf.ttl) if dns_conf.ttl else 300
        except ValueError:
            self.ttl = 300

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        for domain in domains:
            request_body = {"domain": domain.domain_name, "pageNum": 1, "pageSize": 1000}
            data, err = self._request("POST", BAIDU_ENDPOINT + "/v1/domain/resolve/list", request_body)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            records = (data or {}).get("result") or []
            find = False
            for record in records:
                if record.get("domain") == domain.get_sub_domain():
                    self._modify(record, domain, record_type, ip_addr)
                    find = True
                    break
            if not find:
                self._create(domain, record_type, ip_addr)

    def _create(self, domain, record_type: str, ip_addr: str):
        request_body = {
            "domain": domain.get_sub_domain(),
            "rdType": record_type,
            "ttl": self.ttl,
            "rdata": ip_addr,
            "zoneName": domain.domain_name,
        }
        _, err = self._request("POST", BAIDU_ENDPOINT + "/v1/domain/resolve/add", request_body)
        if err is None:
            log("msg.add_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED

    def _modify(self, record: dict, domain, rd_type: str, ip_addr: str):
        if record.get("rdata") == ip_addr:
            log("msg.ip_unchanged", ip_addr, domain)
            return
        request_body = {
            "recordId": record.get("recordId", 0),
            "domain": record.get("domain", ""),
            "view": record.get("view", ""),
            "rdType": rd_type,
            "ttl": record.get("ttl", 0),
            "rdata": ip_addr,
            "zoneName": record.get("zoneName", ""),
        }
        _, err = self._request("POST", BAIDU_ENDPOINT + "/v1/domain/resolve/edit", request_body)
        if err is None:
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED

    def _request(self, method: str, url: str, data):
        json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False) if data is not None else ""
        headers = {}
        baidu_signer(self.dns.get("id", ""), self.dns.get("secret", ""), method, url, headers)
        try:
            resp = self.http_client.do(method, url, data=json_str.encode("utf-8"), headers=headers)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)