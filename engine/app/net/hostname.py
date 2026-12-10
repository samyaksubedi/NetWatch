"""Best-effort device hostname resolution.

Tries, in order: reverse DNS (PTR), then a NetBIOS name query (NBNS, UDP 137)
which many Windows / SMB devices still answer. Returns None when nothing
resolves — discovery then falls back to the vendor label or raw IP. Never
raises; every lookup is wrapped.
"""

from __future__ import annotations

import socket

from app.core.logging import get_logger

log = get_logger(__name__)


def reverse_dns(ip: str, timeout: float = 1.0) -> str | None:
    old = socket.getdefaulttimeout()
    socket.setdefaulttimeout(timeout)
    try:
        name, _, _ = socket.gethostbyaddr(ip)
        host = name.split(".")[0]
        return host or None
    except Exception:
        return None
    finally:
        socket.setdefaulttimeout(old)


def netbios_name(ip: str, timeout: float = 1.0) -> str | None:
    """Send an NBNS node-status query and parse the first registered name."""
    query = (
        b"\xa2\x48"            # transaction id
        b"\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00"
        b"\x20CKAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\x00"  # wildcard name '*'
        b"\x00\x21\x00\x01"   # NBSTAT / IN
    )
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        sock.sendto(query, (ip, 137))
        data, _ = sock.recvfrom(1024)
    except Exception:
        return None
    finally:
        sock.close()

    try:
        count = data[56]
        if count == 0:
            return None
        # First name entry starts at offset 57, 15 bytes of name + 1 type + flags
        name = data[57:72].decode("ascii", "ignore").strip()
        name = name.rstrip("\x00 ").strip()
        return name or None
    except Exception:
        return None


def resolve(ip: str) -> str | None:
    return reverse_dns(ip) or netbios_name(ip)
