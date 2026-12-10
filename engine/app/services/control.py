"""Control service: cutoff, throttle, restore (Plan Steps 2-3).

This is the safety gate. Every mutating action checks
``settings.enable_control`` and refuses otherwise, returning a clear message the
dashboard surfaces. The actual ARP-spoof loop and forward policy live in
``app.net`` and are driven from here.
"""

from __future__ import annotations

import asyncio

from app.config import settings
from app.core.events import Event, EventType, bus
from app.core.logging import get_logger
from app.net.forward import ForwardPolicy
from app.schemas.control import ActionResult
from app.schemas.device import ControlState

log = get_logger(__name__)


class ControlDisabled(RuntimeError):
    """Raised when a control action is attempted while control is disabled."""


class ControlService:
    def __init__(self) -> None:
        # device_id -> live forwarding policy / spoof task handle
        self._policies: dict[str, ForwardPolicy] = {}
        self._spoof_tasks: dict[str, asyncio.Task] = {}

    def _guard(self) -> None:
        if not settings.enable_control:
            raise ControlDisabled(
                "Control actions are disabled. Set NETWATCH_ENABLE_CONTROL=true "
                "to allow cutoff/throttle/block on a network you own."
            )

    def policy(self, device_id: str) -> ForwardPolicy:
        return self._policies.setdefault(device_id, ForwardPolicy())

    async def cutoff(self, device_id: str) -> ActionResult:
        self._guard()
        self.policy(device_id).state = ControlState.CUT
        await self._announce(device_id, ControlState.CUT)
        # TODO(step-2): start/ensure the ARP-spoof loop task for this device.
        return ActionResult(device_id=device_id, ok=True, message="Device cut off.")

    async def throttle(self, device_id: str, percent: int) -> ActionResult:
        self._guard()
        pol = self.policy(device_id)
        pol.throttle_pct = percent
        pol.state = ControlState.CUT if percent == 0 else (
            ControlState.THROTTLED if percent < 100 else ControlState.NORMAL
        )
        await self._announce(device_id, pol.state)
        return ActionResult(
            device_id=device_id, ok=True, message=f"Throttled to {percent}%."
        )

    async def restore(self, device_id: str) -> ActionResult:
        self._guard()
        pol = self.policy(device_id)
        pol.state = ControlState.NORMAL
        pol.throttle_pct = 100
        await self._announce(device_id, ControlState.NORMAL)
        # TODO(step-2): cancel spoof task and send ARP restore packets.
        return ActionResult(device_id=device_id, ok=True, message="Device restored.")

    async def _announce(self, device_id: str, state: ControlState) -> None:
        await bus.publish(
            Event(
                EventType.DEVICE_STATUS_CHANGED,
                {"id": device_id, "state": state.value},
            )
        )


control = ControlService()
