from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

from app.core.config import settings


_BLOCKED_HOSTS = {"localhost", "localhost.localdomain"}
_BLOCKED_SUFFIXES = (".localhost", ".local", ".internal")


def _is_blocked_ip(ip: ipaddress._BaseAddress) -> bool:
    return any((
        ip.is_private,
        ip.is_loopback,
        ip.is_link_local,
        ip.is_multicast,
        ip.is_reserved,
        ip.is_unspecified,
    ))


def validate_public_http_url(url: str) -> None:
    """
    Reject obvious SSRF targets before making outbound HTTP requests.

    This always blocks localhost/private IP literals and internal-looking hostnames.
    When settings.enforce_dns_egress_checks is true, it also resolves hostnames and
    rejects any private/reserved address returned by DNS.
    """
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Outbound URL must be an HTTP/HTTPS URL.")

    host = parsed.hostname.lower().strip("[]")
    if host in _BLOCKED_HOSTS or host.endswith(_BLOCKED_SUFFIXES) or "." not in host:
        raise ValueError(f"Outbound URL host {parsed.hostname!r} is not allowed.")

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None

    if ip is not None:
        if _is_blocked_ip(ip):
            raise ValueError(f"Outbound URL IP {host!r} is not allowed.")
        return

    if settings.enforce_dns_egress_checks:
        try:
            infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
        except socket.gaierror as exc:
            raise ValueError(f"Could not resolve outbound URL host {host!r}.") from exc

        for info in infos:
            resolved_ip = ipaddress.ip_address(info[4][0])
            if _is_blocked_ip(resolved_ip):
                raise ValueError(
                    f"Outbound URL host {host!r} resolves to blocked IP {resolved_ip}."
                )
