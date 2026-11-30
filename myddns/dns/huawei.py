"""huawei DNS provider."""

import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.aliyun_signer import UrlValues
from myddns.util.copy_url_params import copy_url_params
from myddns.util.http_client_util import get_http_response
from myddns.util.huawei_signer import sign_request
from myddns.util.messages import log

HUAWEICLOUD_ENDPOINT = "https://dns.myhuaweicloud.com"


def _records_of(data) -> list:
    return (data or {}).get("records") or (data or {}).get("Records") or []


class Huaweicloud(BaseProvider):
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
            custom_params = domain.get_custom_params()
            params = UrlValues()
            params.set("name", domain.string())
            params.set("type", record_type)

            if custom_params.has("zone_id") and custom_params.has("recordset_id"):
                record, err = self._request(
                    "GET",
                    f"{HUAWEICLOUD_ENDPOINT}/v2.1/zones/{custom_params.get('zone_id')}/recordsets/{custom_params.get('recordset_id')}",
                    params)
                if err is not None:
                    log("msg.query_domain_failed", err)
                    domain.update_status = UPDATED_FAILED
                    return
                self._modify(record or {}, domain, ip_addr)
            else:
                copy_url_params(custom_params, params, None)
                if params.has("recordset_id"):
                    params.set("id", params.get("recordset_id"))
                    params.delete("recordset_id")
                data, err = self._request("GET", HUAWEICLOUD_ENDPOINT + "/v2.1/recordsets", params)
                if err is not None:
                    log("msg.query_domain_failed", err)
                    domain.update_status = UPDATED_FAILED
                    return
                recordsets = (data or {}).get("recordsets") or (data or {}).get("Recordsets") or []
                find = False
                for record in recordsets:
                    if record.get("name") == domain.string() + ".":
                        self._modify(record, domain, ip_addr)
                        find = True
                        break
                if not find:
                    th_id_param_name = ""
                    if custom_params.has("id"):
                        th_id_param_name = "id"
                    elif custom_params.has("recordset_id"):
                        th_id_param_name = "recordset_id"
                    if th_id_param_name:
                        log("msg.domain_not_found_create_param",
                            domain, th_id_param_name, custom_params.get(th_id_param_name))
                    else:
                        self._create(domain, record_type, ip_addr)

    def _create(self, domain, record_type: str, ip_addr: str):
        data, err = self._get_zones(domain)
        if err is not None:
            log("msg.query_domain_failed", err)
            domain.update_status = UPDATED_FAILED
            return
        zones = (data or {}).get("zones") or (data or {}).get("Zones") or []
        if not zones:
            log("msg.root_domain_not_found", domain.domain_name)
            domain.update_status = UPDATED_FAILED
            return
        zone_id = zones[0].get("id", "")
        for z in zones:
            if z.get("name") == domain.domain_name + ".":
                zone_id = z.get("id", "")
                break
        record = {
            "name": domain.string() + ".",
            "type": record_type,
            "ttl": self.ttl,
            "records": [ip_addr],
            "weight": 1,
        }
        result, err = self._request(
            "POST", f"{HUAWEICLOUD_ENDPOINT}/v2.1/zones/{zone_id}/recordsets", record)
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        recs = _records_of(result)
        if recs and recs[0] == ip_addr:
            log("msg.add_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.add_domain_failed", domain, (result or {}).get("status", (result or {}).get("Status", "")))
            domain.update_status = UPDATED_FAILED

    def _modify(self, record: dict, domain, ip_addr: str):
        recs = _records_of(record)
        if recs and recs[0] == ip_addr:
            log("msg.ip_unchanged", ip_addr, domain)
            return
        request = {
            "name": record.get("name", ""),
            "type": record.get("type", ""),
            "records": [ip_addr],
            "ttl": self.ttl,
        }
        zone_id = record.get("zone_id", record.get("ZoneID", ""))
        rid = record.get("id", record.get("ID", ""))
        result, err = self._request(
            "PUT", f"{HUAWEICLOUD_ENDPOINT}/v2.1/zones/{zone_id}/recordsets/{rid}", request)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        recs = _records_of(result)
        if recs and recs[0] == ip_addr:
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.update_domain_failed", domain, (result or {}).get("status", (result or {}).get("Status", "")))
            domain.update_status = UPDATED_FAILED

    def _get_zones(self, domain):
        params = UrlValues({"name": [domain.domain_name]})
        return self._request("GET", HUAWEICLOUD_ENDPOINT + "/v2/zones", params)

    def _request(self, method: str, url_string: str, data):
        headers = {}
        if method == "GET":
            query = data
            body = b""
            url, headers = sign_request(self.dns.get("id", ""), self.dns.get("secret", ""),
                                        method, url_string, query, headers, body)
        else:
            body = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8") if data is not None else b""
            url, headers = sign_request(self.dns.get("id", ""), self.dns.get("secret", ""),
                                        method, url_string, UrlValues(), headers, body)
        headers["content-type"] = "application/json"
        try:
            resp = self.http_client.do(method, url, data=body if method != "GET" else None, headers=headers)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)