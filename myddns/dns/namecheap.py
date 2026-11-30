"""namecheap DNS provider."""

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.messages import log

NAMECHEAP_ENDPOINT = ("https://dynamicdns.park-your-domain.com/update"
                      "?host=#{host}&domain=#{domain}&password=#{password}&ip=#{ip}")


class NameCheap(BaseProvider):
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
        if record_type == "A":
            if self.last_ipv4 == ip_addr:
                log("msg.ipv4_unchanged_skip", "NameCheap")
                return
        else:
            log("msg.namecheap_no_ipv6")
            return
        for domain in domains:
            self._modify(domain, ip_addr)

    def _modify(self, domain, ip_addr: str):
        status, err = self._request(ip_addr, domain)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        if status == "Success":
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.update_domain_failed", domain, status)
            domain.update_status = UPDATED_FAILED

    def _request(self, ip_addr: str, domain):
        url = (NAMECHEAP_ENDPOINT
               .replace("#{host}", domain.get_sub_domain())
               .replace("#{domain}", domain.domain_name)
               .replace("#{password}", self.dns.get("secret", ""))
               .replace("#{ip}", ip_addr))
        try:
            resp = self.http_client.get(url)
        except Exception as e:  # noqa: BLE001
            return None, e
        status = resp.content.decode("utf-8", "replace")
        if "<ErrCount>0</ErrCount>" in status:
            return "Success", None
        return status, None