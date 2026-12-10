"""/devices/{id}/activity — passive hostname feed (Plan Step 4)."""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.api.deps import SessionDep
from app.db.repositories import ActivityRepository
from app.schemas.activity import ActivityRecord, ActivitySource

router = APIRouter(prefix="/devices/{device_id}", tags=["activity"])


@router.get("/activity", response_model=list[ActivityRecord])
async def activity(
    device_id: str,
    session: SessionDep,
    limit: int = Query(default=100, ge=1, le=1000),
) -> list[ActivityRecord]:
    rows = await ActivityRepository(session).recent(device_id, limit)
    return [
        ActivityRecord(
            device_id=r.device_id,
            hostname=r.hostname,
            source=ActivitySource(r.source),
            timestamp=r.timestamp,
        )
        for r in rows
    ]
