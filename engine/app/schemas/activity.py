"""Activity (passive visibility) DTOs.

An activity record is a single observed hostname for a device, captured from a
DNS query or a TLS SNI field. We record the hostname *exactly as seen* — no
classification, no guessing which app produced it.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel


class ActivitySource(StrEnum):
    DNS = "dns"    # observed as a DNS query name
    SNI = "sni"    # observed in a TLS ClientHello SNI field


class ActivityRecord(BaseModel):
    device_id: str
    hostname: str
    source: ActivitySource
    timestamp: datetime
