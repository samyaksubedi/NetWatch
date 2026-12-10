"""Control-action request/response DTOs (cutoff, throttle, blocking)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ThrottleRequest(BaseModel):
    # 100 = full speed, 0 = full cutoff. Values in between slow the device.
    percent: int = Field(ge=0, le=100)


class BlockRequest(BaseModel):
    domain: str = Field(min_length=1, max_length=253)


class BlockedDomain(BaseModel):
    domain: str
    created_at: datetime


class ActionResult(BaseModel):
    device_id: str
    ok: bool
    message: str
