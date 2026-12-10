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
from app.net.forward import ForwarderUnavailable
from app.services.blocking import blocking
from app.services.control import ControlDisabled, control

router = APIRouter(prefix="/devices/{device_id}", tags=["control"])


def _guarded(coro):
    """Translate control-layer exceptions into clean HTTP responses."""

    async def run():
        try:
            return await coro
        except ControlDisabled as exc:
            raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
        except ForwarderUnavailable as exc:
            raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
        except LookupError as exc:
            raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

    return run()


@router.post("/cutoff", response_model=ActionResult)
async def cutoff(device_id: str) -> ActionResult:
    return await _guarded(control.cutoff(device_id))


@router.post("/throttle", response_model=ActionResult)
async def throttle(device_id: str, body: ThrottleRequest) -> ActionResult:
    return await _guarded(control.throttle(device_id, body.percent))


@router.post("/restore", response_model=ActionResult)
async def restore(device_id: str) -> ActionResult:
    return await _guarded(control.restore(device_id))


@router.get("/blocks", response_model=list[BlockedDomain])
async def list_blocks(device_id: str, session: SessionDep) -> list[BlockedDomain]:
    rows = await BlockRepository(session).list(device_id)
    return [BlockedDomain(domain=r.domain, created_at=r.created_at) for r in rows]


@router.post("/block", response_model=ActionResult)
async def block(device_id: str, body: BlockRequest) -> ActionResult:
    await _guarded(blocking.block(device_id, body.domain))
    return ActionResult(device_id=device_id, ok=True, message=f"Blocked {body.domain}.")


@router.delete("/block", response_model=ActionResult)
async def unblock(device_id: str, body: BlockRequest) -> ActionResult:
    await blocking.unblock(device_id, body.domain)
    return ActionResult(device_id=device_id, ok=True, message=f"Unblocked {body.domain}.")
