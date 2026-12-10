"""Smoke tests that run without Npcap/admin (capture gracefully unavailable)."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app


@pytest.mark.asyncio
async def test_health_reports_capability():
    app = create_app()
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.get("/system/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert "capture_available" in body
    assert body["control_enabled"] is False  # safe default


@pytest.mark.asyncio
async def test_control_disabled_by_default():
    app = create_app()
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post("/devices/abc123/cutoff")
    assert res.status_code == 403
