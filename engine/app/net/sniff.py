"""Passive hostname capture: DNS query names + TLS SNI.

Strictly read-only. We parse only metadata that is already unencrypted on the
wire — DNS question names and the SNI field of a TLS ClientHello. We never
decrypt payloads, forge certificates, or MITM content. Hostnames are reported
exactly as captured.
"""

from __future__ import annotations

from collections.abc import Callable

from app.core.logging import get_logger
from app.net.interfaces import CaptureUnavailable
from app.schemas.activity import ActivitySource

log = get_logger(__name__)

# callback(src_ip, hostname, source)
HostnameCallback = Callable[[str, str, ActivitySource], None]

# Capture DNS (udp/53) and TLS handshakes (tcp/443) only.
BPF_FILTER = "udp port 53 or (tcp port 443 and tcp[tcpflags] & tcp-push != 0)"


def _parse_sni(raw: bytes) -> str | None:
    """Extract the SNI host_name from a TLS ClientHello, if present.

    Minimal, defensive parser — returns None on anything unexpected rather than
    raising, because this runs on every 443 packet.
    """
    try:
        if len(raw) < 43 or raw[0] != 0x16:  # not a TLS handshake record
            return None
        # Walk to extensions: skip record header(5) + handshake header(4) +
        # version(2) + random(32) then session id, cipher suites, compression.
        idx = 43
        session_len = raw[idx]
        idx += 1 + session_len
        cipher_len = int.from_bytes(raw[idx:idx + 2], "big")
        idx += 2 + cipher_len
        comp_len = raw[idx]
        idx += 1 + comp_len
        idx += 2  # extensions total length
        while idx + 4 <= len(raw):
            ext_type = int.from_bytes(raw[idx:idx + 2], "big")
            ext_len = int.from_bytes(raw[idx + 2:idx + 4], "big")
            idx += 4
            if ext_type == 0x0000:  # server_name
                # server_name_list(2) + type(1) + name_len(2) + name
                name_len = int.from_bytes(raw[idx + 3:idx + 5], "big")
                name = raw[idx + 5:idx + 5 + name_len]
                return name.decode("ascii", "ignore") or None
            idx += ext_len
    except Exception:
        return None
    return None


def run_sniffer(on_hostname: HostnameCallback, iface: str, stop_filter) -> None:
    """Blocking sniff loop. Run inside a worker thread; `stop_filter` ends it."""
    try:
        from scapy.all import DNSQR, IP, TCP, sniff  # type: ignore
        from scapy.layers.dns import DNS  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise CaptureUnavailable("Scapy not installed; cannot sniff.") from exc

    def handle(pkt) -> None:
        if not pkt.haslayer(IP):
            return
        src = pkt[IP].src
        if pkt.haslayer(DNS) and pkt[DNS].qd is not None and pkt.haslayer(DNSQR):
            try:
                name = pkt[DNSQR].qname.decode("ascii", "ignore").rstrip(".")
                if name:
                    on_hostname(src, name, ActivitySource.DNS)
            except Exception:
                pass
        elif pkt.haslayer(TCP) and pkt[TCP].dport == 443 and bytes(pkt[TCP].payload):
            host = _parse_sni(bytes(pkt[TCP].payload))
            if host:
                on_hostname(src, host, ActivitySource.SNI)

    sniff(filter=BPF_FILTER, prn=handle, store=False, iface=iface, stop_filter=stop_filter)
