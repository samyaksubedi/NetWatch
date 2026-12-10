"""Centralised, environment-driven settings for the engine.

All configuration flows through :data:`settings`. Nothing else in the codebase
should read ``os.environ`` directly — that keeps configuration discoverable and
testable in one place.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENGINE_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Runtime configuration, populated from ``.env`` / environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="NETWATCH_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- API ---
    host: str = "127.0.0.1"
    port: int = 8000
    dashboard_origin: str = "http://localhost:3000"

    # --- Network / capture ---
    interface: str = ""          # blank => auto-detect default-route NIC
    subnet: str = ""             # blank => derive from interface
    scan_interval: int = 15      # seconds between background ARP rescans

    # --- Storage ---
    db_path: str = "data/netwatch.db"

    # --- Safety ---
    # Control actions (cutoff/throttle/block) are REFUSED unless this is true.
    enable_control: bool = False

    # --- Logging ---
    log_level: str = "INFO"

    @property
    def db_file(self) -> Path:
        """Absolute path to the SQLite file, created relative to engine root."""
        p = Path(self.db_path)
        return p if p.is_absolute() else ENGINE_ROOT / p

    @property
    def database_url(self) -> str:
        return f"sqlite+aiosqlite:///{self.db_file}"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
