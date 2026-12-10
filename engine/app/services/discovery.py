"""Device discovery service (Plan Step 1).

Orchestrates ARP sweeps, vendor/hostname/role tagging, persistence and event
publishing, and runs the background rescan loop. Also resolves the gateway and
our-own MAC (needed by the control plane) and maintains an IP->MAC map the
sniffer uses to attribute captured hostnames to devices.

Raw ARP work lives in ``app.net.arp``; this layer turns entries into domain
devices and keeps state in sync.
"""

from __future__ import annotations

import asyncio
import hashlib

from app.config import settings
from app.core.events import Event, EventType, bus
from app.core.logging import get_logger
from app.db.repositories import DeviceRepository
from app.db.session import SessionLocal
from app.net import arp, hostname, oui
from app.net.interfaces import CaptureUnavailable, InterfaceInfo, resolve_interface
from app.schemas.device import DeviceRole

log = get_logger(__name__)


def device_id_for(mac: str) -> str:
    return hashlib.sha1(mac.lower().encode()).hexdigest()[:12]


class DiscoveryService:
    def __init__(self) -> None:
        self._iface: InterfaceInfo | None = None
        self._task: asyncio.Task | None = None
        self._available = False
        self._our_mac = ""
        self._gateway_mac = ""
        # Shared lookups used by other services (sniffer attribution, control).
        self.mac_by_ip: dict[str, str] = {}
        self._seen_ids: set[str] = set()

    # --- properties ---------------------------------------------------------
    @property
    def interface(self) -> InterfaceInfo | None:
        return self._iface

    @property
    def available(self) -> bool:
        return self._available

    @property
    def our_mac(self) -> str:
        return self._our_mac

    @property
    def gateway_mac(self) -> str:
        return self._gateway_mac

    # --- lifecycle ----------------------------------------------------------
    async def start(self) -> None:
        try:
            self._iface = await asyncio.to_thread(resolve_interface)
            self._available = True
        except CaptureUnavailable as exc:
            # Engine still boots; dashboard shows a "capture unavailable" banner
            # instead of crashing. Enables UI work without Npcap/admin.
            self._available = False
            log.warning("Live capture unavailable: %s", exc)
            return
        await self._resolve_endpoints()
        self._task = asyncio.create_task(self._loop(), name="discovery-loop")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()

    async def _resolve_endpoints(self) -> None:
        assert self._iface is not None
        try:
            from scapy.all import get_if_hwaddr  # type: ignore

            self._our_mac = (await asyncio.to_thread(get_if_hwaddr, self._iface.name)).lower()
        except Exception:  # pragma: no cover
            self._our_mac = ""
        if self._iface.gateway_ip:
            try:
                # Needs raw-socket privileges; may fail without admin/root. Not
                # fatal — control actions check for a resolved MAC before use.
                self._gateway_mac = (
                    await asyncio.to_thread(arp.get_mac, self._iface.gateway_ip) or ""
                )
            except Exception:  # pragma: no cover
                self._gateway_mac = ""
        log.info("Endpoints: our_mac=%s gateway_mac=%s", self._our_mac, self._gateway_mac)

    # --- scanning -----------------------------------------------------------
    async def scan_once(self) -> int:
        """Run a single sweep, persist results, emit events. Returns #devices."""
        if not self._available or self._iface is None:
            return 0
        entries = await asyncio.to_thread(arp.sweep, self._iface.subnet)
        async with SessionLocal() as session:
            repo = DeviceRepository(session)
            for e in entries:
                self.mac_by_ip[e.ip] = e.mac
                dev_id = device_id_for(e.mac)
                is_new = dev_id not in self._seen_ids
                fields = dict(
                    id=dev_id,
                    mac=e.mac,
                    ip=e.ip,
                    vendor=await asyncio.to_thread(oui.vendor_for, e.mac),
                    role=self._role_for(e.ip).value,
                )
                # Resolve a human hostname on first sight, and retry on later
                # scans if the previous attempt came back empty (many devices
                # only answer mDNS / NetBIOS sporadically).
                if is_new or not (await self._has_hostname(repo, device_id_for(e.mac))):
                    name = await asyncio.to_thread(hostname.resolve, e.ip)
                    if name:
                        fields["hostname"] = name
                dev = await repo.upsert(**fields)
                self._seen_ids.add(dev_id)
                await bus.publish(
                    Event(
                        EventType.DEVICE_DISCOVERED if is_new else EventType.DEVICE_UPDATED,
                        {"id": dev.id, "ip": dev.ip},
                    )
                )
        await bus.publish(Event(EventType.SCAN_COMPLETE, {"count": len(entries)}))
        return len(entries)

    @staticmethod
    async def _has_hostname(repo: DeviceRepository, dev_id: str) -> bool:
        """Check if a device already has a resolved hostname."""
        row = await repo.get(dev_id)
        return bool(row and row.hostname)

    def _role_for(self, ip: str) -> DeviceRole:
        if self._iface and ip == self._iface.ip:
            return DeviceRole.SELF
        if self._iface and ip == self._iface.gateway_ip:
            return DeviceRole.GATEWAY
        return DeviceRole.DEVICE

    async def _loop(self) -> None:
        while True:
            try:
                await self.scan_once()
            except Exception:  # pragma: no cover
                log.exception("Discovery scan failed")
            await asyncio.sleep(settings.scan_interval)


# Shared singleton, started/stopped by the app lifespan.
discovery = DiscoveryService()
