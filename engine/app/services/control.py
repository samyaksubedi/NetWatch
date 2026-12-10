"""Control service: cutoff, throttle, restore (Plan Steps 2-3) + the MITM.

This is the safety gate. Every mutating action checks
``settings.enable_control`` and refuses otherwise. It owns per-device forwarding
policies and drives the two net primitives:

* :data:`app.net.spoofer.spoofer` — ARP-poisons controlled devices so their
  traffic transits this host (needed by every control action).
* :data:`app.net.forward.forwarder` — the WinDivert transit loop that enforces
  throttle / block / cut on that traffic.

Cutoff needs only the spoofer (spoof + don't forward). Throttle and block need
the forwarder; if WinDivert is missing they raise :class:`ForwarderUnavailable`
and the API surfaces a clear message.
"""

from __future__ import annotations

from app.config import settings
from app.core.events import Event, EventType, bus
from app.core.logging import get_logger
from app.db.repositories import DeviceRepository
from app.db.session import SessionLocal
from app.net.forward import ForwarderUnavailable, ForwardPolicy, forwarder
from app.net.spoofer import spoofer
from app.schemas.control import ActionResult
from app.schemas.device import ControlState
from app.services.discovery import discovery

log = get_logger(__name__)


async def _persist_state(device_id: str, state: ControlState, throttle_pct: int = 100) -> None:
    """Write the control state to the DB so it survives a page refresh."""
    async with SessionLocal() as session:
        repo = DeviceRepository(session)
        row = await repo.get(device_id)
        if row is not None:
            row.state = state.value
            row.throttle_pct = throttle_pct
            await session.commit()


class ControlDisabled(RuntimeError):
    """Raised when a control action is attempted while control is disabled."""


class ControlService:
    def __init__(self) -> None:
        self._policies: dict[str, ForwardPolicy] = {}   # device_id -> policy
        self._ip_by_id: dict[str, str] = {}             # device_id -> ip
        self._id_by_ip: dict[str, str] = {}             # ip -> device_id

    # --- helpers ------------------------------------------------------------
    def _guard(self) -> None:
        if not settings.enable_control:
            raise ControlDisabled(
                "Control actions are disabled. Set NETWATCH_ENABLE_CONTROL=true "
                "to allow cutoff/throttle/block on a network you own."
            )

    def policy(self, device_id: str) -> ForwardPolicy:
        return self._policies.setdefault(device_id, ForwardPolicy())

    def policy_for_ip(self, ip: str) -> ForwardPolicy | None:
        dev_id = self._id_by_ip.get(ip)
        return self._policies.get(dev_id) if dev_id else None

    async def _endpoint(self, device_id: str) -> tuple[str, str]:
        """Return (ip, mac) for a device, or raise if unknown/uncontrollable."""
        async with SessionLocal() as session:
            row = await DeviceRepository(session).get(device_id)
        if row is None:
            raise LookupError(f"Device {device_id} not found.")
        if row.role != "device":
            raise PermissionError("The self device and gateway are protected.")
        return row.ip, row.mac

    def _configure_spoofer(self) -> None:
        iface = discovery.interface
        if iface is None or not discovery.our_mac or not discovery.gateway_mac:
            raise RuntimeError(
                "MITM unavailable: interface/gateway not resolved (need Npcap + admin)."
            )
        spoofer.configure(iface.gateway_ip, discovery.gateway_mac, discovery.our_mac)

    async def _attach(self, device_id: str, require_forwarder: bool) -> None:
        """Bring a device under MITM control; optionally require the forwarder."""
        ip, mac = await self._endpoint(device_id)
        self._configure_spoofer()
        self._ip_by_id[device_id] = ip
        self._id_by_ip[ip] = device_id
        spoofer.add(ip, mac)
        if require_forwarder:
            forwarder.start(self.policy_for_ip)  # may raise ForwarderUnavailable
        elif forwarder.running:
            forwarder.start(self.policy_for_ip)  # keep lookup fresh

    def _detach(self, device_id: str) -> None:
        ip = self._ip_by_id.pop(device_id, None)
        if ip:
            self._id_by_ip.pop(ip, None)
            spoofer.remove(ip)
        self._policies.pop(device_id, None)
        if not self._policies:
            forwarder.stop()

    # --- actions ------------------------------------------------------------
    async def cutoff(self, device_id: str) -> ActionResult:
        self._guard()
        await self._attach(device_id, require_forwarder=False)
        self.policy(device_id).state = ControlState.CUT
        await _persist_state(device_id, ControlState.CUT, 0)
        await self._announce(device_id, ControlState.CUT)
        return ActionResult(device_id=device_id, ok=True, message="Device cut off.")

    async def throttle(self, device_id: str, percent: int) -> ActionResult:
        self._guard()
        if percent >= 100:
            return await self.restore(device_id)
        state = ControlState.CUT if percent == 0 else ControlState.THROTTLED
        # 0% == cutoff (no forwarder needed); otherwise we need the forwarder.
        await self._attach(device_id, require_forwarder=(state is ControlState.THROTTLED))
        pol = self.policy(device_id)
        pol.throttle_pct = percent
        pol.state = state
        await _persist_state(device_id, state, percent)
        await self._announce(device_id, state)
        return ActionResult(
            device_id=device_id, ok=True, message=f"Throttled to {percent}%."
        )

    async def restore(self, device_id: str) -> ActionResult:
        self._guard()
        self._detach(device_id)
        await _persist_state(device_id, ControlState.NORMAL)
        await self._announce(device_id, ControlState.NORMAL)
        return ActionResult(device_id=device_id, ok=True, message="Device restored.")

    async def ensure_forwarder(self, device_id: str) -> None:
        """Used by the blocking service: device must be under MITM + forwarder."""
        self._guard()
        await self._attach(device_id, require_forwarder=True)
        pol = self.policy(device_id)
        if pol.state is ControlState.NORMAL:
            # Blocking alone keeps the device otherwise normal.
            pol.throttle_pct = 100

    async def _announce(self, device_id: str, state: ControlState) -> None:
        await bus.publish(
            Event(EventType.DEVICE_STATUS_CHANGED, {"id": device_id, "state": state.value})
        )


control = ControlService()

__all__ = ["control", "ControlService", "ControlDisabled", "ForwarderUnavailable"]
