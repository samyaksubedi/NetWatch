"""MAC -> vendor lookup (OUI database) for friendly device labels.

Uses ``mac-vendor-lookup`` which ships a local OUI table (refreshable). Returns
None rather than raising when a prefix is unknown, so discovery never fails on a
missing vendor.

Important: ``MacLookup.lookup()`` internally does
``loop.run_until_complete(async_lookup.lookup(mac))`` which crashes inside an
already-running asyncio loop (FastAPI/uvicorn) with *RuntimeError: Cannot run
the event loop while another loop is running*. So we load the vendor prefixes
dict eagerly and do a plain dict get — no coroutine, no event loop needed.
"""

from __future__ import annotations

import asyncio
from functools import lru_cache

from app.core.logging import get_logger

log = get_logger(__name__)


@lru_cache(maxsize=1)
def _prefixes() -> dict[bytes, bytes] | None:
    """Load the OUI prefix dict (sync, one-time). Returns the raw dict or None."""
    try:
        from mac_vendor_lookup import MacLookup  # type: ignore

        ml = MacLookup()
        al = ml.async_lookup
        # load_vendors is a coroutine; run it in a temporary loop if none is
        # running, otherwise schedule it on the running loop via a thread.
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        if loop and loop.is_running():
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(1) as pool:
                pool.submit(lambda: asyncio.run(al.load_vendors())).result(timeout=10)
        else:
            asyncio.run(al.load_vendors())
        log.info("OUI table loaded: %d prefixes", len(al.prefixes or {}))
        return al.prefixes
    except Exception as exc:  # pragma: no cover
        log.warning("mac-vendor-lookup unavailable: %s", exc)
        return None


def _sanitise(mac: str) -> str:
    """Normalise a MAC to uppercase hex (no separators), e.g. 'B41D62C231D0'."""
    return mac.upper().replace(":", "").replace("-", "").replace(".", "")


@lru_cache(maxsize=4096)
def vendor_for(mac: str) -> str | None:
    """Look up the vendor for *mac* using the local OUI prefix table.

    Pure dict lookup — safe to call from sync code inside an async event loop.
    """
    prefixes = _prefixes()
    if prefixes is None:
        return None
    prefix = _sanitise(mac)[:6].encode("utf-8")
    entry = prefixes.get(prefix)
    return entry.decode("utf-8") if entry else None
