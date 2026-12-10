"""MAC -> vendor lookup (OUI database) for friendly device labels.

Uses ``mac-vendor-lookup`` which ships a local OUI table (refreshable). Returns
None rather than raising when a prefix is unknown, so discovery never fails on a
missing vendor.
"""

from __future__ import annotations

from functools import lru_cache

from app.core.logging import get_logger

log = get_logger(__name__)


@lru_cache(maxsize=1)
def _lookup():
    try:
        from mac_vendor_lookup import MacLookup  # type: ignore

        return MacLookup()
    except Exception as exc:  # pragma: no cover
        log.warning("mac-vendor-lookup unavailable: %s", exc)
        return None


@lru_cache(maxsize=4096)
def vendor_for(mac: str) -> str | None:
    ml = _lookup()
    if ml is None:
        return None
    try:
        return ml.lookup(mac)
    except Exception:
        return None
