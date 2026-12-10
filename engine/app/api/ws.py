"""WebSocket endpoint: streams live events to connected dashboards.

Subscribes to the in-process event bus and relays every event as JSON. One
socket per dashboard tab; the bus fans out to all of them.
"""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.events import bus
from app.core.logging import get_logger

log = get_logger(__name__)
router = APIRouter(tags=["ws"])


@router.websocket("/ws")
async def ws_events(socket: WebSocket) -> None:
    await socket.accept()
    log.info("Dashboard connected to /ws")
    try:
        async for event in bus.subscribe():
            await socket.send_json({"type": event.type.value, "data": event.data})
    except WebSocketDisconnect:
        log.info("Dashboard disconnected from /ws")
