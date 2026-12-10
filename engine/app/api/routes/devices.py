"""/devices — discovery & labelling (Plan Step 1)."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException

from app.api.deps import SessionDep
from app.config import settings
from app.db.repositories import DeviceRepository
from app.schemas.device import (
    ControlState,
    Device,
    DeviceLabelUpdate,
    DeviceRole,
)
from app.services.discovery import discovery

router = APIRouter(prefix="/devices", tags=["devices"])


def _as_utc(dt):
    """Treat naive timestamps (SQLite drops tzinfo) as UTC so clients that
    parse ISO strings localize them correctly instead of guessing local time."""
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _to_schema(row) -> Device:
    last_seen = _as_utc(row.last_seen)
    first_seen = _as_utc(row.first_seen)
    age = (datetime.now(UTC) - last_seen).total_seconds()
    return Device(
        id=row.id,
        ip=row.ip,
        mac=row.mac,
        hostname=row.hostname,
        vendor=row.vendor,
        role=DeviceRole(row.role),
        state=ControlState(row.state),
        throttle_pct=row.throttle_pct,
        is_online=age <= settings.offline_after,
        first_seen=first_seen,
        last_seen=last_seen,
    )


@router.get("", response_model=list[Device])
async def list_devices(session: SessionDep) -> list[Device]:
    rows = await DeviceRepository(session).list()
    return [_to_schema(r) for r in rows]


@router.get("/{device_id}", response_model=Device)
async def get_device(device_id: str, session: SessionDep) -> Device:
    row = await DeviceRepository(session).get(device_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return _to_schema(row)


@router.patch("/{device_id}/label", response_model=Device)
async def set_label(device_id: str, body: DeviceLabelUpdate, session: SessionDep) -> Device:
    repo = DeviceRepository(session)
    row = await repo.get(device_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Device not found")
    row.hostname = body.hostname
    await session.commit()
    await session.refresh(row)
    return _to_schema(row)


@router.post("/rescan")
async def rescan() -> dict[str, int]:
    count = await discovery.scan_once()
    return {"devices": count}
