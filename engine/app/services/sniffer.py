"""Passive visibility service (Plan Step 4).

Wraps the blocking Scapy sniffer in a background thread, debounces repeated
hostnames per device, persists activity, and pushes live lines to the event
bus. Read-only — see ``app.net.sniff`` for the capture constraints.
"""

from __future__ import annotations

import asyncio
import threading
import time

from app.core.events import Event, EventType, bus
from app.core.logging import get_logger
from app.db.repositories import ActivityRepository
from app.db.session import SessionLocal
from app.net import sniff
from app.net.interfaces import CaptureUnavailable
from app.schemas.activity import ActivitySource
from app.services.discovery import device_id_for, discovery

log = get_logger(__name__)

# Suppress duplicate (ip, hostname) lines seen within this window (seconds).
_DEBOUNCE = 5.0


class SnifferService:
    def __init__(self) -> None:
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._recent: dict[tuple[str, str], float] = {}
        self._loop: asyncio.AbstractEventLoop | None = None
        self._ip_to_mac: dict[str, str] = {}

    def start(self) -> None:
        if not discovery.available or discovery.interface is None:
            log.warning("Sniffer not started: capture unavailable.")
            return
        self._loop = asyncio.get_event_loop()
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, args=(discovery.interface.name,), daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run(self, iface: str) -> None:
        try:
            sniff.run_sniffer(self._on_hostname, iface, lambda _p: self._stop.is_set())
        except CaptureUnavailable as exc:  # pragma: no cover
            log.warning("Sniffer stopped: %s", exc)

    def _on_hostname(self, src_ip: str, hostname: str, source: ActivitySource) -> None:
        key = (src_ip, hostname)
        now = time.monotonic()
        if now - self._recent.get(key, 0) < _DEBOUNCE:
            return
        self._recent[key] = now
        # Map IP -> device id via MAC (best-effort; falls back to ip-derived id).
        device_id = device_id_for(self._ip_to_mac.get(src_ip, src_ip))
        if self._loop:
            asyncio.run_coroutine_threadsafe(
                self._persist_and_emit(device_id, hostname, source), self._loop
            )

    async def _persist_and_emit(
        self, device_id: str, hostname: str, source: ActivitySource
    ) -> None:
        async with SessionLocal() as session:
            await ActivityRepository(session).add(device_id, hostname, source.value)
        await bus.publish(
            Event(
                EventType.ACTIVITY,
                {"device_id": device_id, "hostname": hostname, "source": source.value},
            )
        )


sniffer = SnifferService()
