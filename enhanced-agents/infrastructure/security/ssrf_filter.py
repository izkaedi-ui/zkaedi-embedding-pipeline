"""
ssrf_filter.py — SSRF (API7) Outbound Target Filter
====================================================
Prevents Server-Side Request Forgery by blocking outbound webhook calls
targeting internal loopback, metadata, or private RFC 1918 IP addresses.
"""

import ipaddress
import urllib.parse
from typing import Tuple

BLOCKED_IP_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),       # Loopback
    ipaddress.ip_network("10.0.0.0/8"),        # Private RFC 1918
    ipaddress.ip_network("172.16.0.0/12"),     # Private RFC 1918
    ipaddress.ip_network("192.168.0.0/16"),    # Private RFC 1918
    ipaddress.ip_network("169.254.0.0/16"),    # Link-local / Cloud metadata (AWS 169.254.169.254)
    ipaddress.ip_network("::1/128"),           # IPv6 Loopback
    ipaddress.ip_network("fc00::/7"),          # IPv6 Unique Local
]


def validate_outbound_url(target_url: str) -> Tuple[bool, str]:
    """API7:2023 — SSRF Protection Filter.
    Parses destination URL and rejects loopback, RFC 1918, or cloud metadata endpoints.
    """
    if not target_url or not str(target_url).strip():
        return False, "empty_target_url"

    parsed = urllib.parse.urlparse(target_url)
    if parsed.scheme not in ("http", "https"):
        return False, f"unsupported_scheme_{parsed.scheme}"

    hostname = parsed.hostname
    if not hostname:
        return False, "missing_hostname"

    if hostname.lower() in ("localhost", "127.0.0.1", "0.0.0.0", "metadata.google.internal"):
        return False, f"blocked_private_hostname_{hostname}"

    try:
        ip = ipaddress.ip_address(hostname)
        for net in BLOCKED_IP_NETWORKS:
            if ip in net:
                return False, f"blocked_private_ip_range_{ip}"
    except ValueError:
        # Hostname is a domain string (e.g., api.stripe.com)
        pass

    return True, "valid_outbound_target"
