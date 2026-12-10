"""/devices/{id}/... control actions (Plan Steps 2-3, 5)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.api.deps import SessionDep
from app.db.repositories import BlockRepository
from app.schemas.control import (
    ActionResult,
    BlockedDomain,
    BlockRequest,
    ThrottleRequest,
)
from app.services.blocking import blocking
from app.services.control import ControlDisabled, control

router = APIRouter(prefix="/devices/{device_id}", tags=["control"])


def _as_http(exc: ControlDisabled) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


@router.post("/cutoff", response_model=ActionResult)
async def cutoff(device_id: str) -> ActionResult:
    try:
        return await control.cutoff(device_id)
    except ControlDisabled as exc:
        raise _as_http(exc) from exc


@router.post("/throttle", response_model=ActionResult)
async def throttle(device_id: str, body: ThrottleRequest) -> ActionResult:
    try:
        return await control.throttle(device_id, body.percent)
    except ControlDisabled as exc:
        raise _as_http(exc) from exc


@router.post("/restore", response_model=ActionResult)
async def restore(device_id: str) -> ActionResult:
    try:
        return await control.restore(device_id)
    except ControlDisabled as exc:
        raise _as_http(exc) from exc


@router.get("/blocks", response_model=list[BlockedDomain])
async def list_blocks(device_id: str, session: SessionDep) -> list[BlockedDomain]:
    rows = await BlockRepository(session).list(device_id)
    return [BlockedDomain(domain=r.domain, created_at=r.created_at) for r in rows]


@router.post("/block", response_model=ActionResult)
async def block(device_id: str, body: BlockRequest) -> ActionResult:
    try:
        await blocking.block(device_id, body.domain)
    except ControlDisabled as exc:
        raise _as_http(exc) from exc
    return ActionResult(device_id=device_id, ok=True, message=f"Blocked {body.domain}.")


@router.delete("/block", response_model=ActionResult)
async def unblock(device_id: str, body: BlockRequest) -> ActionResult:
    await blocking.unblock(device_id, body.domain)
    return ActionResult(device_id=device_id, ok=True, message=f"Unblocked {body.domain}.")
