"""SSRF guards for web fetch/search (OpenClaw/Hermes-inspired)."""
from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

_BLOCKED_HOSTNAMES = frozenset(
    {
        "metadata.google.internal",
        "metadata.goog",
        "localhost",
    }
)
_ALWAYS_BLOCKED_IPS = frozenset(
    {
        ipaddress.ip_address("169.254.169.254"),
        ipaddress.ip_address("169.254.170.2"),
        ipaddress.ip_address("169.254.169.253"),
        ipaddress.ip_address("100.100.100.200"),
        ipaddress.ip_address("::ffff:169.254.169.254"),
        ipaddress.ip_address("::ffff:169.254.170.2"),
    }
)
_PRIVATE_NETWORKS = (
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
)


class SsrFBlockedError(ValueError):
    pass


def _resolve_addresses(hostname: str) -> list[str]:
    try:
        infos = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SsrFBlockedError(f"Could not resolve host {hostname!r}: {exc}") from exc
    return [info[4][0] for info in infos]


def _is_private_ip(ip: ipaddress._BaseAddress) -> bool:
    if ip in _ALWAYS_BLOCKED_IPS:
        return True
    if any(ip in net for net in _PRIVATE_NETWORKS):
        return True
    return bool(getattr(ip, "is_private", False) or getattr(ip, "is_loopback", False))


def validate_url(url: str, *, allow_private: bool = False, allow_self_hosted_http: bool = False) -> None:
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        raise SsrFBlockedError(f"Unsupported URL scheme: {parsed.scheme!r}")
    hostname = (parsed.hostname or "").lower()
    if not hostname:
        raise SsrFBlockedError("URL is missing a hostname")
    if hostname in _BLOCKED_HOSTNAMES:
        raise SsrFBlockedError(f"Blocked hostname: {hostname}")

    if parsed.scheme == "http:" and not allow_self_hosted_http:
        addresses = _resolve_addresses(hostname)
        if not all(_is_private_ip(ipaddress.ip_address(addr)) for addr in addresses):
            raise SsrFBlockedError("HTTP URLs must target private/loopback hosts only")

    if allow_private or allow_self_hosted_http:
        return

    for addr in _resolve_addresses(hostname):
        ip = ipaddress.ip_address(addr)
        if _is_private_ip(ip):
            raise SsrFBlockedError(f"Blocked private/internal address: {addr}")
