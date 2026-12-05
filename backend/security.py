"""Module 1 (part): URL security validation.

Hardened version of the original is_safe_url(): same SSRF rule (http/https + public IPs only) plus
- rejects embedded credentials (user:pass@host) and non-standard ports,
- also blocks unspecified / multicast addresses and IPv4-mapped IPv6 addresses of private hosts.
"""
import ipaddress
import socket
from urllib.parse import urlparse

from .config import ALLOWED_PORTS


def _ip_is_blocked(ip) -> bool:
    if getattr(ip, "ipv4_mapped", None):          # ::ffff:127.0.0.1 style bypass
        ip = ip.ipv4_mapped
    return (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
            or ip.is_multicast or ip.is_unspecified)


def is_safe_url(url: str) -> bool:
    """Block SSRF: only http(s), only public IP addresses, standard ports, no embedded credentials."""
    try:
        p = urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname:
            return False
        if p.username or p.password or p.port not in ALLOWED_PORTS:
            return False
    except ValueError:
        return False
    try:
        for info in socket.getaddrinfo(p.hostname, None):
            if _ip_is_blocked(ipaddress.ip_address(info[4][0].split("%")[0])):
                return False
    except Exception:
        return False
    return True
