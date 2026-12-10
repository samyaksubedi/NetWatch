"""SQLAlchemy ORM models — the persistent v1 schema (SQLite).

Kept deliberately small; see docs/ARCHITECTURE.md for the migration path to
Postgres. A device is keyed by MAC (stable across DHCP lease changes).
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class DeviceModel(Base):
    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)  # derived from MAC
    mac: Mapped[str] = mapped_column(String(17), unique=True, index=True)
    ip: Mapped[str] = mapped_column(String(45))
    hostname: Mapped[str | None] = mapped_column(String(128), nullable=True)
    vendor: Mapped[str | None] = mapped_column(String(128), nullable=True)
    role: Mapped[str] = mapped_column(String(16), default="device")
    state: Mapped[str] = mapped_column(String(16), default="normal")
    throttle_pct: Mapped[int] = mapped_column(Integer, default=100)
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    blocks: Mapped[list["BlockedDomainModel"]] = relationship(
        back_populates="device", cascade="all, delete-orphan"
    )


class BlockedDomainModel(Base):
    __tablename__ = "blocked_domains"
    __table_args__ = (UniqueConstraint("device_id", "domain", name="uq_device_domain"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"))
    domain: Mapped[str] = mapped_column(String(253))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    device: Mapped[DeviceModel] = relationship(back_populates="blocks")


class ActivityModel(Base):
    __tablename__ = "activity"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(String(32), index=True)
    hostname: Mapped[str] = mapped_column(String(253))
    source: Mapped[str] = mapped_column(String(8))  # dns | sni
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
