"""namesilo DNS provider (XML API)."""

import xml.etree.ElementTree as ET

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.messages import log, log_str

NAMESILO_LIST_RECORD_ENDPOINT = "https://www.namesilo.com/api/dnsListRecords?version=1&type=xml&key=#{password}&domain=#{domain}"
NAMESILO_ADD_RECORD_ENDPOINT = "https://www.namesilo.com/api/dnsAddRecord?version=1&type=xml&key=#{password}&domain=#{domain}&rrhost=#{host}&rrtype=#{recordType}&rrvalue=#{ip}&rrttl=3600"
NAMESILO_UPDATE_RECORD_ENDPOINT = "https://www.namesilo.com/api/dnsUpdateRecord?version=1&type=xml&key=#{password}&domain=#{domain}&rrhost=#{host}&rrid=#{recordID}&rrvalue=#{ip}&rrttl=3600"


def _text(elem, tag, default=""):
    if elem is None:
        return default
    node = elem.find(tag)
    return node.text if node is not None and node.text is not None else default


class NameSilo(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.last_ipv4 = ipv4cache.addr
        self.last_ipv6 = ipv6cache.addr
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
            if domain.sub_domain == "":
                domain.sub_domain = "@"
            items, err = self._list_records(domain)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            record = None
            for item in items:
                if _text(item, "host") == domain.sub_domain and _text(item, "type") == record_type:
                    record = item
                    break
            is_add = record is None
            record_id = ""
            if not is_add:
                record_id = _text(record, "record_id")
                if _text(record, "value") == ip_addr:
                    log("msg.ip_unchanged", ip_addr, domain)
                    continue
            self._modify(domain, record_id, record_type, ip_addr, is_add)

    def _modify(self, domain, record_id: str, record_type: str, ip_addr: str, is_add: bool):
        if is_add:
            request_type = "msg.action_add"
            result, err = self._request(ip_addr, domain, "", record_type, NAMESILO_ADD_RECORD_ENDPOINT)
        else:
            request_type = "msg.action_update"
            result, err = self._request(ip_addr, domain, record_id, "", NAMESILO_UPDATE_RECORD_ENDPOINT)
        if err is not None:
            log("msg.exception", err)
            domain.update_status = UPDATED_FAILED
            return
        code, detail = 0, ""
        try:
            root = ET.fromstring(result)
            reply = root.find("reply")
            code = int(_text(reply, "code", "0") or 0)
            detail = _text(reply, "detail")
        except (ET.ParseError, ValueError):
            pass
        if code == 300:
            log("msg.resolve_ok_with_action", log_str(request_type), domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.resolve_failed_with_action", log_str(request_type), domain, detail)
            domain.update_status = UPDATED_FAILED

    def _list_records(self, domain):
        result, err = self._request("", domain, "", "", NAMESILO_LIST_RECORD_ENDPOINT)
        if err is not None:
            return None, err
        try:
            root = ET.fromstring(result)
        except ET.ParseError as e:
            return None, e
        reply = root.find("reply")
        items = reply.findall("resource_record") if reply is not None else []
        return items, None

    def _request(self, ip_addr: str, domain, record_id: str, record_type: str, url: str):
        url = (url
               .replace("#{host}", domain.sub_domain)
               .replace("#{domain}", domain.domain_name)
               .replace("#{password}", self.dns.get("secret", ""))
               .replace("#{recordID}", record_id)
               .replace("#{recordType}", record_type)
               .replace("#{ip}", ip_addr))
        try:
            resp = self.http_client.get(url)
        except Exception as e:  # noqa: BLE001
            return "", e
        return resp.content.decode("utf-8", "replace"), None