"""Best-effort device hostname resolution.

Tries, in order: reverse DNS (PTR), NetBIOS name query (NBNS, UDP 137), and
mDNS reverse PTR (multicast UDP 5353) which many phones, IoT devices and Apple
devices answer. Returns None when nothing resolves — discovery then falls back
to the vendor label or raw IP. Never raises; every lookup is wrapped.
"""

from __future__ import annotations

import socket
import struct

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


def _encode_dns_name(name: str) -> bytes:
    """Encode a DNS name as a sequence of length-prefixed labels."""
    parts = []
    for label in name.split("."):
        encoded = label.encode("ascii")
        parts.append(struct.pack("B", len(encoded)) + encoded)
    parts.append(b"\x00")
    return b"".join(parts)


def mdns_reverse(ip: str, timeout: float = 1.5) -> str | None:
    """Query mDNS (multicast 224.0.0.251:5353) for a reverse PTR record.

    Many phones (iPhone, Android), Apple TV, Chromecast, IoT etc. advertise
    their hostname via mDNS. This catches devices that don't answer regular
    reverse DNS or NetBIOS.
    """
    # Build the reverse lookup name: e.g. "69.1.168.192.in-addr.arpa"
    octets = ip.split(".")
    ptr_name = ".".join(reversed(octets)) + ".in-addr.arpa"

    # DNS query header: random ID, standard query, 1 question
    query = struct.pack("!HHHHHH", 0x0000, 0x0000, 1, 0, 0, 0)
    query += _encode_dns_name(ptr_name)
    query += struct.pack("!HH", 12, 1)  # QTYPE=PTR(12), QCLASS=IN(1)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        sock.sendto(query, ("224.0.0.251", 5353))
        data, _ = sock.recvfrom(1500)
    except Exception:
        return None
    finally:
        sock.close()

    try:
        # Parse DNS response — skip header (12 bytes) + question section
        offset = 12
        # Skip questions
        qdcount = struct.unpack("!H", data[4:6])[0]
        for _ in range(qdcount):
            while data[offset] != 0:
                offset += data[offset] + 1
            offset += 5  # null terminator + QTYPE(2) + QCLASS(2)

        # Read answer
        ancount = struct.unpack("!H", data[6:8])[0]
        if ancount == 0:
            return None

        # Parse first answer RR
        # Skip name (may be compressed)
        if data[offset] & 0xC0 == 0xC0:
            offset += 2  # compressed pointer
        else:
            while data[offset] != 0:
                offset += data[offset] + 1
            offset += 1

        rtype, rclass, _ttl, rdlength = struct.unpack("!HHiH", data[offset : offset + 10])
        offset += 10

        if rtype != 12:  # not PTR
            return None

        # Parse the PTR target domain name
        labels: list[str] = []
        end = offset + rdlength
        pos = offset
        while pos < end and data[pos] != 0:
            if data[pos] & 0xC0 == 0xC0:
                # Compressed pointer
                ptr_offset = struct.unpack("!H", data[pos : pos + 2])[0] & 0x3FFF
                # Follow pointer to read label
                while data[ptr_offset] != 0:
                    length = data[ptr_offset]
                    if length & 0xC0 == 0xC0:
                        break
                    chunk = data[ptr_offset + 1 : ptr_offset + 1 + length]
                    labels.append(chunk.decode("utf-8", "replace"))
                    ptr_offset += length + 1
                break
            length = data[pos]
            labels.append(data[pos + 1 : pos + 1 + length].decode("utf-8", "replace"))
            pos += length + 1

        if not labels:
            return None

        # Return first label (hostname), strip .local suffix
        hostname = labels[0]
        return hostname if hostname else None
    except Exception:
        return None


def resolve(ip: str) -> str | None:
    """Try all resolution methods in order."""
    return reverse_dns(ip) or netbios_name(ip) or mdns_reverse(ip)
