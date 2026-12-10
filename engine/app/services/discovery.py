"""Device discovery service (Plan Step 1).

Orchestrates ARP sweeps, vendor/role tagging, persistence and event publishing.
Runs a background rescan loop. The raw ARP work lives in ``app.net.arp``; this
layer turns entries into domain devices and keeps state in sync.
"""

from __future__ import annotations

import asyncio
import hashlib

from app.config import settings
from app.core.events import Event, EventType, bus
from app.core.logging import get_logger
from app.db.repositories import DeviceRepository
from app.db.session import SessionLocal
from app.net import arp, oui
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

    @property
    def interface(self) -> InterfaceInfo | None:
        return self._iface

    @property
    def available(self) -> bool:
        return self._available

    async def start(self) -> None:
        try:
            self._iface = await asyncio.to_thread(resolve_interface)
            self._available = True
        except CaptureUnavailable as exc:
            # Engine still boots; dashboard shows a clear "capture unavailable"
            # banner instead of crashing. Enables UI work without Npcap/admin.
            self._available = False
            log.warning("Live capture unavailable: %s", exc)
            return
        self._task = asyncio.create_task(self._loop(), name="discovery-loop")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()

    async def scan_once(self) -> int:
        """Run a single sweep, persist results, emit events. Returns #devices."""
        if not self._available or self._iface is None:
            return 0
        entries = await asyncio.to_thread(arp.sweep, self._iface.subnet)
        async with SessionLocal() as session:
            repo = DeviceRepository(session)
            for e in entries:
                role = self._role_for(e.ip)
                vendor = await asyncio.to_thread(oui.vendor_for, e.mac)
                dev = await repo.upsert(
                    id=device_id_for(e.mac),
                    mac=e.mac,
                    ip=e.ip,
                    vendor=vendor,
                    role=role.value,
                )
                await bus.publish(
                    Event(EventType.DEVICE_UPDATED, {"id": dev.id, "ip": dev.ip})
                )
        await bus.publish(Event(EventType.SCAN_COMPLETE, {"count": len(entries)}))
        return len(entries)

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
