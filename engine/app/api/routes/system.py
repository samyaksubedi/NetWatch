"""/system — health, capability and interface status for the dashboard."""

from __future__ import annotations

from fastapi import APIRouter

from app import __version__
from app.config import settings
from app.services.discovery import discovery

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health")
async def health() -> dict:
    """Lets the dashboard show capability banners (capture / control state)."""
    iface = discovery.interface
    return {
        "status": "ok",
        "version": __version__,
        "capture_available": discovery.available,
        "control_enabled": settings.enable_control,
        "interface": None
        if iface is None
        else {"name": iface.name, "ip": iface.ip, "subnet": iface.subnet,
              "gateway": iface.gateway_ip},
        "scan_interval": settings.scan_interval,
    }
