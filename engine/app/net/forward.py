"""Software packet forwarding for spoofed devices: throttle, block, cutoff.

Once a device is ARP-spoofed, its traffic transits this host. This module
decides the fate of each transiting packet per the device's
:class:`ForwardPolicy`:

* NORMAL    -> reinject 1:1 (pass through)
* THROTTLED -> token bucket on bytes (rate = throttle_max_bps * pct%); over
               budget packets are dropped, so TCP backs off
* CUT       -> drop everything (device looks offline)
* blocked   -> drop packets to/from a blocked domain's resolved IPs

The transit interception uses WinDivert (via ``pydivert``) at its
NETWORK_FORWARD layer — the correct Windows mechanism for handling packets
that pass *through* a host. ``pydivert`` is imported lazily; if it is missing,
throttle/block are unavailable (cutoff still works via the spoofer alone), and
:class:`ForwarderUnavailable` is raised so the control service can report it.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from app.config import settings
from app.core.logging import get_logger
from app.schemas.device import ControlState

log = get_logger(__name__)


class ForwarderUnavailable(RuntimeError):
    """Raised when transit forwarding is requested but WinDivert is missing."""


@dataclass(slots=True)
class TokenBucket:
    """Classic byte token bucket. Thread-safety is the caller's (per-device)."""

    rate: float                 # bytes per second
    capacity: float
    tokens: float = 0.0
    last: float = field(default_factory=time.monotonic)

    def allow(self, size: int) -> bool:
        now = time.monotonic()
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens >= size:
            self.tokens -= size
            return True
        return False


@dataclass(slots=True)
class ForwardPolicy:
    """Per-device forwarding decision inputs, owned by the control service."""

    state: ControlState = ControlState.NORMAL
    throttle_pct: int = 100
    blocked_ips: set[str] = field(default_factory=set)
    _bucket: TokenBucket | None = None

    def bucket(self) -> TokenBucket:
        rate = settings.throttle_max_bps * (self.throttle_pct / 100)
        if self._bucket is None:
            self._bucket = TokenBucket(rate=rate, capacity=max(rate, 1))
        else:
            self._bucket.rate = rate
            self._bucket.capacity = max(rate, 1)
        return self._bucket

    def verdict(self, device_ip: str, src_ip: str, dst_ip: str, size: int) -> bool:
        """Return True to forward the packet, False to drop it."""
        if self.state is ControlState.CUT:
            return False
        remote = dst_ip if src_ip == device_ip else src_ip
        if remote in self.blocked_ips:
            return False
        if self.state is ControlState.THROTTLED and self.throttle_pct < 100:
            return self.bucket().allow(size)
        return True


# policy_for(device_ip) -> ForwardPolicy | None
PolicyLookup = Callable[[str], "ForwardPolicy | None"]


class Forwarder:
    """Runs the WinDivert transit loop while any device is under control."""

    def __init__(self) -> None:
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._lookup: PolicyLookup | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, lookup: PolicyLookup) -> None:
        if self.running:
            self._lookup = lookup
            return
        # Fail fast if pydivert/WinDivert is not installed, before starting a
        # thread that would die silently and leave the caller thinking it worked.
        try:
            import pydivert  # type: ignore  # noqa: F401
        except Exception as exc:
            raise ForwarderUnavailable(
                "pydivert/WinDivert not available. Throttle and per-domain block "
                "need WinDivert installed; cutoff still works without it."
            ) from exc
        self._lookup = lookup
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="forwarder", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        try:
            import pydivert  # type: ignore
        except Exception as exc:  # pragma: no cover
            raise ForwarderUnavailable(
                "pydivert/WinDivert not available. Throttle and per-domain block "
                "need WinDivert installed; cutoff still works without it."
            ) from exc

        # NETWORK_FORWARD: packets transiting this host (our spoofed devices).
        with pydivert.WinDivert(
            "ip", layer=pydivert.Layer.NETWORK_FORWARD
        ) as w:
            log.info("Forwarder (WinDivert) started")
            for packet in w:
                if self._stop.is_set():
                    break
                policy = None
                if self._lookup is not None:
                    policy = self._lookup(packet.src_addr) or self._lookup(packet.dst_addr)
                if policy is None:
                    w.send(packet)  # not our device — pass through untouched
                    continue
                device_ip = (
                    packet.src_addr
                    if self._lookup and self._lookup(packet.src_addr)
                    else packet.dst_addr
                )
                size = len(packet.raw)
                if policy.verdict(device_ip, packet.src_addr, packet.dst_addr, size):
                    w.send(packet)
                # else: drop (do not reinject)
        log.info("Forwarder stopped")


forwarder = Forwarder()
