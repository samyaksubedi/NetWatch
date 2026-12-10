"""Device-related API DTOs (the wire contract the dashboard consumes)."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class DeviceRole(str, Enum):
    SELF = "self"          # this machine (the engine host)
    GATEWAY = "gateway"    # the router / default gateway
    DEVICE = "device"      # everything else on the LAN


class ControlState(str, Enum):
    NORMAL = "normal"
    THROTTLED = "throttled"
    CUT = "cut"


class Device(BaseModel):
    id: str = Field(description="Stable id (derived from MAC).")
    ip: str
    mac: str
    hostname: str | None = None
    vendor: str | None = None
    role: DeviceRole = DeviceRole.DEVICE
    state: ControlState = ControlState.NORMAL
    throttle_pct: int = Field(default=100, ge=0, le=100)
    is_online: bool = True
    first_seen: datetime
    last_seen: datetime


class DeviceLabelUpdate(BaseModel):
    """User-assigned friendly name for a device."""

    hostname: str = Field(min_length=1, max_length=64)
