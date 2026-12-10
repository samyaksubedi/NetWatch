"""ARP operations: subnet sweep (discovery) and spoofing (control).

Discovery is read-only and safe. Spoofing is a *control* action and is only ever
invoked through the control service, which enforces ``settings.enable_control``.
All Scapy calls are isolated here and run in a worker thread by callers (Scapy
is blocking); this module stays synchronous and framework-agnostic.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.logging import get_logger
from app.net.interfaces import CaptureUnavailable

log = get_logger(__name__)


@dataclass(slots=True)
class ArpEntry:
    ip: str
    mac: str


def sweep(subnet: str, timeout: float = 2.0) -> list[ArpEntry]:
    """Broadcast an ARP who-has across ``subnet`` and return live IP/MAC pairs."""
    try:
        from scapy.all import ARP, Ether, srp  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise CaptureUnavailable("Scapy not installed; cannot ARP-sweep.") from exc

    request = Ether(dst="ff:ff:ff:ff:ff:ff") / ARP(pdst=subnet)
    answered, _ = srp(request, timeout=timeout, verbose=False)
    entries = [ArpEntry(ip=rcv.psrc, mac=rcv.hwsrc.lower()) for _, rcv in answered]
    log.debug("ARP sweep %s found %d hosts", subnet, len(entries))
    return entries


def get_mac(ip: str, timeout: float = 2.0, retries: int = 2) -> str | None:
    """Resolve a single IP to its MAC via a unicast ARP who-has."""
    try:
        from scapy.all import ARP, Ether, srp  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise CaptureUnavailable("Scapy not installed; cannot resolve MAC.") from exc

    pkt = Ether(dst="ff:ff:ff:ff:ff:ff") / ARP(pdst=ip)
    answered, _ = srp(pkt, timeout=timeout, retry=retries, verbose=False)
    for _, rcv in answered:
        return rcv.hwsrc.lower()
    return None


def spoof(target_ip: str, target_mac: str, spoof_ip: str) -> None:
    """Tell ``target`` that ``spoof_ip`` is at our MAC (one poison packet).

    Sent as an explicit Layer-2 *unicast* frame addressed to the target's MAC.
    Using scapy's L3 ``send`` here instead makes Windows/Npcap broadcast the
    reply ("MAC address to reach destination not found") and the poison fails to
    land, so cutoff/throttle silently do nothing. ``hwsrc``/Ether ``src`` default
    to our own NIC MAC, which is exactly the lie we want (spoof_ip is at us).

    Called repeatedly by the control service while a device is cut/throttled.
    """
    from scapy.all import ARP, Ether, sendp  # type: ignore

    frame = Ether(dst=target_mac) / ARP(
        op=2, psrc=spoof_ip, pdst=target_ip, hwdst=target_mac
    )
    sendp(frame, verbose=False)


def restore(target_ip: str, target_mac: str, source_ip: str, source_mac: str) -> None:
    """Heal the ARP cache by unicasting the correct mapping several times."""
    from scapy.all import ARP, Ether, sendp  # type: ignore

    frame = Ether(dst=target_mac) / ARP(
        op=2, psrc=source_ip, hwsrc=source_mac, pdst=target_ip, hwdst=target_mac
    )
    sendp(frame, count=5, inter=0.2, verbose=False)
