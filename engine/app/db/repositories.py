"""Repositories: the only place that reads/writes the ORM.

Services depend on these, not on SQLAlchemy queries directly, so storage can
evolve (indexes, Postgres, retention policies) without rippling into logic.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ActivityModel, BlockedDomainModel, DeviceModel


class DeviceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list(self) -> list[DeviceModel]:
        res = await self.session.execute(select(DeviceModel))
        return list(res.scalars().all())

    async def get(self, device_id: str) -> DeviceModel | None:
        return await self.session.get(DeviceModel, device_id)

    async def upsert(self, **fields) -> DeviceModel:
        existing = await self.session.get(DeviceModel, fields["id"])
        if existing is None:
            existing = DeviceModel(**fields)
            self.session.add(existing)
        else:
            for key, value in fields.items():
                setattr(existing, key, value)
        # Every sighting refreshes last_seen so a device stays "online" while it
        # keeps answering sweeps (the insert default only fires once).
        existing.last_seen = datetime.now(UTC)
        await self.session.commit()
        await self.session.refresh(existing)
        return existing


class ActivityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, device_id: str, hostname: str, source: str) -> None:
        self.session.add(
            ActivityModel(device_id=device_id, hostname=hostname, source=source)
        )
        await self.session.commit()

    async def recent(self, device_id: str, limit: int = 100) -> list[ActivityModel]:
        res = await self.session.execute(
            select(ActivityModel)
            .where(ActivityModel.device_id == device_id)
            .order_by(ActivityModel.timestamp.desc())
            .limit(limit)
        )
        return list(res.scalars().all())


class BlockRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list(self, device_id: str) -> list[BlockedDomainModel]:
        res = await self.session.execute(
            select(BlockedDomainModel).where(BlockedDomainModel.device_id == device_id)
        )
        return list(res.scalars().all())

    async def add(self, device_id: str, domain: str) -> BlockedDomainModel:
        row = BlockedDomainModel(device_id=device_id, domain=domain.lower().strip())
        self.session.add(row)
        await self.session.commit()
        await self.session.refresh(row)
        return row

    async def remove(self, device_id: str, domain: str) -> None:
        await self.session.execute(
            delete(BlockedDomainModel).where(
                BlockedDomainModel.device_id == device_id,
                BlockedDomainModel.domain == domain.lower().strip(),
            )
        )
        await self.session.commit()
