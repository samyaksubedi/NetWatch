"""Unit tests for the control plane that don't need Npcap/admin."""

from __future__ import annotations

import pytest

from app.net.forward import ForwardPolicy, TokenBucket
from app.schemas.device import ControlState


def test_token_bucket_limits_throughput():
    # 100 bytes/sec, start empty.
    bucket = TokenBucket(rate=100, capacity=100, tokens=0)
    # First large packet is dropped (no tokens yet).
    assert bucket.allow(100) is False


def test_policy_cut_drops_everything():
    pol = ForwardPolicy(state=ControlState.CUT)
    assert pol.verdict("10.0.0.5", "10.0.0.5", "1.1.1.1", 200) is False


def test_policy_blocks_remote_ip():
    pol = ForwardPolicy(state=ControlState.NORMAL, blocked_ips={"1.1.1.1"})
    # outbound to a blocked remote -> drop
    assert pol.verdict("10.0.0.5", "10.0.0.5", "1.1.1.1", 200) is False
    # inbound from a blocked remote -> drop
    assert pol.verdict("10.0.0.5", "1.1.1.1", "10.0.0.5", 200) is False
    # unrelated remote -> forward
    assert pol.verdict("10.0.0.5", "10.0.0.5", "8.8.8.8", 200) is True


def test_policy_normal_forwards():
    pol = ForwardPolicy(state=ControlState.NORMAL)
    assert pol.verdict("10.0.0.5", "10.0.0.5", "8.8.8.8", 200) is True


@pytest.mark.asyncio
async def test_throttle_full_speed_is_restore():
    """throttle(100) should short-circuit to restore (refused when disabled)."""
    from app.services.control import ControlDisabled, control

    with pytest.raises(ControlDisabled):
        await control.throttle("deadbeef0001", 100)
