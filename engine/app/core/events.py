"""A tiny in-process async event bus.

The capture/discovery services publish events (new device, activity line,
status change); the WebSocket layer subscribes and fans them out to connected
dashboards. Keeping this behind an interface means we can later swap the
in-memory bus for Redis pub/sub (see docs/ARCHITECTURE.md) without touching
producers or consumers.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class EventType(StrEnum):
    DEVICE_DISCOVERED = "device.discovered"
    DEVICE_UPDATED = "device.updated"
    DEVICE_LOST = "device.lost"
    DEVICE_STATUS_CHANGED = "device.status_changed"
    ACTIVITY = "activity"
    SCAN_COMPLETE = "scan.complete"


@dataclass(slots=True)
class Event:
    type: EventType
    data: dict[str, Any] = field(default_factory=dict)


class EventBus:
    """Fan-out bus: every subscriber gets its own bounded queue."""

    def __init__(self, max_queue: int = 1000) -> None:
        self._subscribers: set[asyncio.Queue[Event]] = set()
        self._max_queue = max_queue

    async def publish(self, event: Event) -> None:
        for q in list(self._subscribers):
            if q.full():
                # Drop the oldest to keep live feeds flowing under load.
                _ = q.get_nowait()
            q.put_nowait(event)

    async def subscribe(self) -> AsyncIterator[Event]:
        q: asyncio.Queue[Event] = asyncio.Queue(maxsize=self._max_queue)
        self._subscribers.add(q)
        try:
            while True:
                yield await q.get()
        finally:
            self._subscribers.discard(q)


# Shared singleton used across the app.
bus = EventBus()
