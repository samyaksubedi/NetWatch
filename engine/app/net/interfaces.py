"""Interface / subnet detection helpers.

Resolves which NIC and subnet the engine should operate on, honouring the
explicit config overrides and otherwise deriving from the default route.
Safe to import without Npcap installed; functions raise CaptureUnavailable
only when actually invoked without the capture backend.
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass

from app.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)


class CaptureUnavailable(RuntimeError):
    """Raised when raw-NIC capture is requested but Npcap/Scapy is missing."""


@dataclass(slots=True)
class InterfaceInfo:
    name: str          # Scapy interface identifier
    ip: str            # our IPv4 on that interface
    subnet: str        # CIDR, e.g. 192.168.1.0/24
    gateway_ip: str    # default gateway IPv4


def _try_import_scapy():
    try:
        from scapy.all import conf, get_if_addr  # type: ignore

        return conf, get_if_addr
    except Exception as exc:  # pragma: no cover - depends on host
        raise CaptureUnavailable(
            "Scapy/Npcap not available. Install Npcap and run the engine with "
            "administrator privileges to enable live capture."
        ) from exc


def resolve_interface() -> InterfaceInfo:
    """Resolve the active interface, honouring NETWATCH_INTERFACE/SUBNET."""
    conf, get_if_addr = _try_import_scapy()

    iface = settings.interface or conf.iface
    ip = get_if_addr(iface)
    if not ip or ip == "0.0.0.0":
        raise CaptureUnavailable(f"No IPv4 address found on interface {iface!r}.")

    subnet = settings.subnet or str(
        ipaddress.ip_network(f"{ip}/24", strict=False)
    )
    gateway_ip = settings.gateway or _detect_gateway(conf, ip, subnet)

    log.info("Resolved interface=%s ip=%s subnet=%s gw=%s", iface, ip, subnet, gateway_ip)
    return InterfaceInfo(name=str(iface), ip=ip, subnet=subnet, gateway_ip=gateway_ip)


def _detect_gateway(conf, ip: str, subnet: str) -> str:
    """Find the default gateway, preferring one inside our own subnet.

    Scapy's route table can carry stray default routes (e.g. a VPN/virtual
    adapter advertising 192.0.2.1), so we gather every candidate gateway and
    pick the one that actually sits in our subnet before falling back.
    """
    net = ipaddress.ip_network(subnet, strict=False)
    candidates: list[str] = []

    # Gateways from the route to a public IP (what we'd actually use).
    for probe in ("8.8.8.8", "1.1.1.1"):
        try:
            gw = conf.route.route(probe)[2]
            if gw and gw != "0.0.0.0":
                candidates.append(gw)
        except Exception:
            pass
    # Every gateway in the route table (route tuple: net, mask, gw, iface, ...).
    try:
        for route in conf.route.routes:
            gw = route[2]
            if gw and gw != "0.0.0.0":
                candidates.append(gw)
    except Exception:
        pass

    for gw in candidates:
        try:
            if ipaddress.ip_address(gw) in net:
                return gw
        except ValueError:
            continue
    return candidates[0] if candidates else ""
