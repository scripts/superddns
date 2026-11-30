"""aliesa DNS provider (Aliyun ESA)."""

import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.aliyun_signer import UrlValues, aliyun_signer
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log

ALIESA_ENDPOINT = "https://esa.cn-hangzhou.aliyuncs.com/"


class Aliesa(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        self.site_cache = {}
        self.domain_cache = {}

    def add_update_domain_records(self):
        self.site_cache = {}
        self.domain_cache = self.domains.get_all_new_ip_result("A/AAAA")
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        self._add_update_domain_records("A/AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        for dt in self.domain_cache.values():
            if dt.record_type != record_type:
                continue
            site, err = self._get_site(dt)
            if err is not None:
                log("msg.query_domain_failed", err)
                dt.set_update_status(UPDATED_FAILED)
                return
            if not site.get("SiteId"):
                log("msg.root_domain_not_found", dt.primary.domain_name)
                dt.set_update_status(UPDATED_FAILED)
                return

            pool_id, origins, err = self._get_origin_pool(site, dt)
            if err is not None:
                log("msg.query_domain_failed", err)
                dt.set_update_status(UPDATED_FAILED)
                return
            if origins:
                self._update_origin_pool(site, dt, pool_id, origins)
                return

            record, err = self._get_record(site, dt, "A/AAAA")
            if err is not None:
                log("msg.query_domain_failed", err)
                dt.set_update_status(UPDATED_FAILED)
                return
            if record.get("RecordId"):
                self._modify(record, dt, "A/AAAA")
            else:
                self._create(site, dt, "A/AAAA")

    def _create(self, site: dict, dt, record_type: str):
        domain = dt.primary
        ip_addr = dt.get_ip_addr_pool(",")
        params = domain.get_custom_params()
        params.set("Action", "CreateRecord")
        params.set("SiteId", str(site.get("SiteId", 0)))
        params.set("RecordName", domain.string())
        params.set("Type", record_type)
        params.set("Data", '{"Value":"' + ip_addr + '"}')
        params.set("Ttl", self.ttl)

        if site.get("AccessType") == "CNAME" and not params.has("Proxied"):
            params.set("Proxied", "true")
        if params.has("Proxied") and not params.has("BizName"):
            params.set("BizName", "web")

        result, err = self._request("POST", params)
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            dt.set_update_status(UPDATED_FAILED)
            return
        if result and result.get("RecordId"):
            log("msg.add_domain_ok", domain, ip_addr)
            dt.set_update_status(UPDATED_SUCCESS)
        else:
            log("msg.add_domain_failed", domain, "msg.alidns_record_id_empty")
            dt.set_update_status(UPDATED_FAILED)

    def _modify(self, record: dict, dt, record_type: str):
        domain = dt.primary
        ip_addr = dt.get_ip_addr_pool(",")
        if ((record.get("Data") or {}).get("Value")) == ip_addr:
            log("msg.ip_unchanged", ip_addr, domain)
            return
        params = domain.get_custom_params()
        params.set("Action", "UpdateRecord")
        params.set("RecordId", str(record.get("RecordId", 0)))
        params.set("Type", record_type)
        params.set("Data", '{"Value":"' + ip_addr + '"}')
        params.set("Ttl", self.ttl)
        result, err = self._request("POST", params)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            dt.set_update_status(UPDATED_FAILED)
            return
        # Do not check RecordId: a successful update also returns 0
        log("msg.update_domain_ok", domain, ip_addr)
        dt.set_update_status(UPDATED_SUCCESS)

    def _get_record(self, site: dict, dt, record_type: str):
        domain = dt.primary
        params = UrlValues()
        params.set("Action", "ListRecords")
        params.set("SiteId", str(site.get("SiteId", 0)))
        params.set("RecordName", domain.string())
        params.set("Type", record_type)
        data, err = self._request("GET", params)
        records = (data or {}).get("Records") or []
        if err is not None or not records:
            return {}, err
        record_id = domain.get_custom_params().get("RecordId")
        if record_id:
            for r in records:
                if str(r.get("RecordId", 0)) == record_id:
                    return r, None
        return records[0], None

    def _get_site(self, dt):
        domain = dt.primary
        if domain.domain_name in self.site_cache:
            return self.site_cache[domain.domain_name], None
        site_id_str = domain.get_custom_params().get("SiteId")
        try:
            site_id = int(site_id_str)
        except (TypeError, ValueError):
            site_id = 0
        if site_id:
            return {"AccessType": "CNAME", "SiteName": domain.domain_name, "SiteId": site_id}, None

        params = UrlValues()
        params.set("Action", "ListSites")
        params.set("SiteName", domain.domain_name)
        data, err = self._request("GET", params)
        if err is not None:
            return {}, err
        sites = (data or {}).get("Sites") or []
        if not sites:
            return {}, None
        result = sites[0]
        self.site_cache[domain.domain_name] = result
        return result, None

    def _get_origin_pool(self, site: dict, dt):
        sub = dt.primary.sub_domain
        if not sub.endswith(".origin-pool"):
            return 0, [], None
        name = sub[:-len(".origin-pool")]
        params = UrlValues()
        params.set("Action", "ListOriginPools")
        params.set("SiteId", str(site.get("SiteId", 0)))
        params.set("Name", name)
        params.set("MatchType", "exact")
        data, err = self._request("GET", params)
        pool_id, origins = 0, []
        pools = (data or {}).get("OriginPools") or []
        if err is None and pools:
            pool_id = pools[0].get("Id", 0)
            origins = pools[0].get("Origins") or []
        return pool_id, origins, err

    def _update_origin_pool(self, site: dict, dt, pool_id, origins: list):
        need_update = False
        count = len(dt.domains)
        for origin in origins:
            for i, d in enumerate(dt.domains):
                name = d.get_custom_params().get("Name")
                if origin.get("Name") != name:
                    continue
                address = dt.ip_addrs[i]
                if origin.get("Address") != address:
                    origin["Address"] = address
                    need_update = True
                count -= 1
                break

        domain = dt.primary
        ip_addr = dt.get_ip_addr_pool(",")
        if count > 0:
            log("msg.update_domain_failed", domain, "msg.aliesa_add_origin_unsupported")
            dt.set_update_status(UPDATED_FAILED)
            return
        if not need_update:
            log("msg.ip_unchanged", ip_addr, domain)
            return

        params = UrlValues()
        params.set("Action", "UpdateOriginPool")
        params.set("SiteId", str(site.get("SiteId", 0)))
        params.set("Id", str(pool_id))
        params.set("Origins", json.dumps(origins, separators=(",", ":")))
        result, err = self._request("POST", params)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            dt.set_update_status(UPDATED_FAILED)
            return
        if result and result.get("Id"):
            log("msg.update_domain_ok", domain, ip_addr)
            dt.set_update_status(UPDATED_SUCCESS)
        else:
            log("msg.update_domain_failed", domain, "msg.aliesa_origin_pool_empty")
            dt.set_update_status(UPDATED_FAILED)

    def _request(self, method: str, params):
        aliyun_signer(self.dns.get("id", ""), self.dns.get("secret", ""), params, method, "2024-09-10")
        try:
            resp = self.http_client.do(method, ALIESA_ENDPOINT + "?" + params.encode())
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)