"""Per-device domain blocking (Plan Step 5).

Maintains the blocklist, resolves domains to IP ranges, and feeds those ranges
into the device's forward policy so matching packets are dropped while the
device is spoofed. Resolution is best-effort and refreshed periodically, since
CDNs rotate IPs.
"""

from __future__ import annotations

import asyncio
import socket

from app.core.logging import get_logger
from app.db.repositories import BlockRepository
from app.db.session import SessionLocal
from app.services.control import control

log = get_logger(__name__)


class BlockingService:
    async def resolve(self, domain: str) -> set[str]:
        """Resolve a domain to its current set of IPv4 addresses."""
        try:
            infos = await asyncio.to_thread(socket.getaddrinfo, domain, 443)
            return {info[4][0] for info in infos}
        except Exception:
            return set()

    async def block(self, device_id: str, domain: str) -> None:
        # Enforces the safety gate and ensures the forwarder is running (needed
        # to actually drop the resolved IPs); raises if control is disabled or
        # WinDivert is unavailable.
        await control.ensure_forwarder(device_id)
        async with SessionLocal() as session:
            await BlockRepository(session).add(device_id, domain)
        ips = await self.resolve(domain)
        control.policy(device_id).blocked_ips |= ips
        log.info("Blocked %s for %s (%d ips)", domain, device_id, len(ips))

    async def unblock(self, device_id: str, domain: str) -> None:
        async with SessionLocal() as session:
            await BlockRepository(session).remove(device_id, domain)
        # Simplest correct approach: recompute the device's blocked set.
        await self.refresh(device_id)

    async def refresh(self, device_id: str) -> None:
        async with SessionLocal() as session:
            rows = await BlockRepository(session).list(device_id)
        all_ips: set[str] = set()
        for row in rows:
            all_ips |= await self.resolve(row.domain)
        control.policy(device_id).blocked_ips = all_ips


blocking = BlockingService()
