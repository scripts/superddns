"""tencent_cloud DNS provider (DNSPod API 3.0)."""

import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log
from myddns.util.tencent_cloud_signer import tencent_cloud_signer, DNSPOD

TENCENT_CLOUD_ENDPOINT = "https://dnspod.tencentcloudapi.com"
TENCENT_CLOUD_VERSION = "2021-03-23"


def _status_error(data) -> tuple:
    err = (((data or {}).get("Response") or {}).get("Error")) or {}
    return err.get("Code", "") or "", err.get("Message", "") or ""


class TencentCloud(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        try:
            self.ttl = int(dns_conf.ttl) if dns_conf.ttl else 600
        except ValueError:
            self.ttl = 600

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        for domain in domains:
            data, err = self._get_record_list(domain, record_type)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            resp = (data or {}).get("Response") or {}
            total = ((resp.get("RecordCountInfo") or {}).get("TotalCount")) or 0
            record_list = resp.get("RecordList") or []
            if total > 0:
                record_selected = record_list[0]
                params = domain.get_custom_params()
                if params.has("RecordId"):
                    for i in range(min(total, len(record_list))):
                        if str(record_list[i].get("RecordId", 0)) == params.get("RecordId"):
                            record_selected = record_list[i]
                self._modify(record_selected, domain, record_type, ip_addr)
            else:
                self._create(domain, record_type, ip_addr)

    def _create(self, domain, record_type: str, ip_addr: str):
        record = {
            "Domain": domain.domain_name,
            "SubDomain": domain.get_sub_domain(),
            "RecordType": record_type,
            "RecordLine": self._get_record_line(domain),
            "Value": ip_addr,
            "TTL": self.ttl,
        }
        data, err = self._request("CreateRecord", record)
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        code, message = _status_error(data)
        if code == "":
            log("msg.add_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.add_domain_failed", domain, message)
            domain.update_status = UPDATED_FAILED

    def _modify(self, record: dict, domain, record_type: str, ip_addr: str):
        if record.get("Value") == ip_addr:
            log("msg.ip_unchanged", ip_addr, domain)
            return
        record = dict(record)
        record["Domain"] = domain.domain_name
        record["SubDomain"] = domain.get_sub_domain()
        record["RecordType"] = record_type
        record["RecordLine"] = self._get_record_line(domain)
        record["Value"] = ip_addr
        record["TTL"] = self.ttl
        data, err = self._request("ModifyRecord", record)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        code, message = _status_error(data)
        if code == "":
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.update_domain_failed", domain, message)
            domain.update_status = UPDATED_FAILED

    def _get_record_list(self, domain, record_type: str):
        record = {
            "Domain": domain.domain_name,
            "Subdomain": domain.get_sub_domain(),
            "RecordType": record_type,
            "RecordLine": self._get_record_line(domain),
        }
        return self._request("DescribeRecordList", record)

    def _get_record_line(self, domain) -> str:
        params = domain.get_custom_params()
        if params.has("RecordLine"):
            return params.get("RecordLine")
        return "msg.default"

    def _request(self, action: str, data):
        json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False) if data is not None else ""
        headers = {"Content-Type": "application/json", "X-TC-Version": TENCENT_CLOUD_VERSION}
        tencent_cloud_signer(self.dns.get("id", ""), self.dns.get("secret", ""), headers,
                             action, json_str, DNSPOD)
        try:
            resp = self.http_client.do("POST", TENCENT_CLOUD_ENDPOINT,
                                       data=json_str.encode("utf-8"), headers=headers)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)