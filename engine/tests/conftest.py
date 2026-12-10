"""Shared test fixtures.

Tests assert NetWatch's *safe defaults* (control disabled), so they must not
depend on the operator's live .env — an armed engine (NETWATCH_ENABLE_CONTROL
=true) would otherwise flip these assertions. This autouse fixture pins control
off for every test; a test that needs it armed can monkeypatch it back on.
"""

from __future__ import annotations

import pytest

from app.config import settings


@pytest.fixture(autouse=True)
def _safe_control_default(monkeypatch):
    monkeypatch.setattr(settings, "enable_control", False)
