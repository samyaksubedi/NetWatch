"""FastAPI application factory and lifespan.

Wires the layers together: config -> db -> services (discovery/sniffer) ->
API routes + WebSocket. Run with::

    uvicorn app.main:app --host 127.0.0.1 --port 8000

Control actions remain disabled unless NETWATCH_ENABLE_CONTROL=true.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api import ws
from app.api.routes import activity, control, devices, system
from app.config import settings
from app.core.logging import configure_logging, get_logger
from app.db.session import init_db
from app.net.forward import forwarder
from app.net.spoofer import spoofer
from app.services.discovery import discovery
from app.services.sniffer import sniffer

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    log.info("Starting NetWatch engine v%s", __version__)
    await init_db()
    await discovery.start()
    sniffer.start()
    try:
        yield
    finally:
        # Order matters: stop capture/control, then heal every poisoned ARP
        # cache so the LAN is left exactly as we found it.
        sniffer.stop()
        forwarder.stop()
        spoofer.stop()
        await discovery.stop()
        log.info("NetWatch engine stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title="NetWatch Engine",
        version=__version__,
        description="Passive LAN visibility and per-device control.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.dashboard_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(system.router)
    app.include_router(devices.router)
    app.include_router(control.router)
    app.include_router(activity.router)
    app.include_router(ws.router)
    return app


app = create_app()
