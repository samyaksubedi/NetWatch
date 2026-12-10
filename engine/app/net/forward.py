"""Forwarding / throttling / per-device domain dropping (control plane).

When a device is being spoofed, its traffic flows through us. This module
decides what happens to each forwarded packet:

* NORMAL   -> forward 1:1
* THROTTLED -> token-bucket: forward a fraction, delay/drop the rest
* CUT      -> drop everything (device appears offline)
* blocked  -> drop packets whose destination IP matches a blocked domain's
              resolved ranges, regardless of state

This is a scaffold with the policy surface defined; the OS-level packet-forward
hook (WinDivert / Npcap inject) is wired in during Plan steps 2-3 & 5.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.schemas.device import ControlState


@dataclass(slots=True)
class ForwardPolicy:
    """Per-device forwarding decision inputs, held by the control service."""

    state: ControlState = ControlState.NORMAL
    throttle_pct: int = 100
    blocked_ips: set[str] = field(default_factory=set)

    def should_drop(self, dst_ip: str) -> bool:
        if self.state is ControlState.CUT:
            return True
        if dst_ip in self.blocked_ips:
            return True
        return False
