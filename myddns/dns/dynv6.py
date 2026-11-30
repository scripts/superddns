"""dynv6 DNS provider."""

import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS, UPDATED_NOTHING
from myddns.dns.base import BaseProvider
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log

DYNV6_ENDPOINT = "https://dynv6.com"


class Dynv6(BaseProvider):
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
            is_find_zone, find_zone, is_main, err = self._find_zone(domain)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            if not is_find_zone:
                log("msg.root_domain_not_found", domain)
                domain.update_status = UPDATED_FAILED
                continue
            zone_id = str(find_zone.get("id", 0))
            if is_main:
                if (record_type == "A" and find_zone.get("ipv4address") == ip_addr) or \
                   (record_type == "AAAA" and find_zone.get("ipv6prefix") == ip_addr):
                    log("msg.ip_unchanged", ip_addr, domain)
                    domain.update_status = UPDATED_NOTHING
                else:
                    self._modify_main(domain, zone_id, record_type, ip_addr)
            else:
                if not self._process_sub_domain(domain, find_zone):
                    log("msg.domain_invalid", domain)
                    domain.update_status = UPDATED_FAILED
                    continue
                is_find_record, find_record, err = self._find_record(domain, zone_id, record_type)
                if err is not None:
                    log("msg.query_domain_failed", err)
                    domain.update_status = UPDATED_FAILED
                    return
                if is_find_record:
                    if find_record.get("type") == record_type and find_record.get("data") == ip_addr:
                        log("msg.ip_unchanged", ip_addr, domain)
                        domain.update_status = UPDATED_NOTHING
                    else:
                        self._modify(domain, zone_id, find_record, record_type, ip_addr)
                else:
                    self._create(domain, zone_id, record_type, ip_addr)

    def _process_sub_domain(self, domain, zone: dict) -> bool:
        zone_name = zone.get("name", "")
        sub_domain_len = len(domain.string()) - len(zone_name) - 1
        if sub_domain_len <= 0:
            return False
        sub_domain = domain.string()[:sub_domain_len]
        domain.domain_name = zone_name
        domain.sub_domain = sub_domain
        return True

    def _find_zone(self, domain):
        zones, err = self._request("GET", DYNV6_ENDPOINT + "/api/v2/zones", None)
        if err is not None:
            return False, {}, False, err
        for z in zones or []:
            if domain.string().endswith(z.get("name", "")):
                return True, z, domain.string() == z.get("name"), None
        return False, {}, False, None

    def _find_record(self, domain, zone_id: str, record_type: str):
        records, err = self._request("GET", DYNV6_ENDPOINT + "/api/v2/zones/" + zone_id + "/records", None)
        if err is not None:
            return False, {}, err
        for r in records or []:
            if r.get("name") == domain.sub_domain and r.get("type") == record_type:
                return True, r, None
        return False, {}, None

    def _modify_main(self, domain, zone_id: str, record_type: str, ip_addr: str):
        req = {"id": 0, "name": "", "ipv4address": "", "ipv6prefix": ""}
        if record_type == "A":
            req["ipv4address"] = ip_addr
        else:
            req["ipv6prefix"] = ip_addr
        _, err = self._request("PATCH", DYNV6_ENDPOINT + "/api/v2/zones/" + zone_id, req)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
        else:
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS

    def _create(self, domain, zone_id: str, record_type: str, ip_addr: str):
        req = {"id": 0, "zoneID": 0, "name": domain.sub_domain, "type": record_type, "data": ip_addr}
        _, err = self._request("POST", DYNV6_ENDPOINT + "/api/v2/zones/" + zone_id + "/records", req)
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
        else:
            log("msg.add_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS

    def _modify(self, domain, zone_id: str, record: dict, record_type: str, ip_addr: str):
        record = dict(record)
        record["type"] = record_type
        record["data"] = ip_addr
        record.setdefault("id", 0)
        record.setdefault("zoneID", 0)
        record.setdefault("name", "")
        record_id = str(record.get("id", 0))
        _, err = self._request("PATCH", DYNV6_ENDPOINT + "/api/v2/zones/" + zone_id + "/records/" + record_id, record)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
        else:
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS

    def _request(self, method: str, url: str, data):
        json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False) if data is not None else ""
        headers = {
            "Authorization": "Bearer " + self.dns.get("secret", ""),
            "Content-Type": "application/json",
        }
        try:
            resp = self.http_client.do(method, url, data=json_str.encode("utf-8"), headers=headers)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)