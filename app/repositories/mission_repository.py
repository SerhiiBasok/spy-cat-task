from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Mission


class MissionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, mission: Mission) -> Mission:
        self.db.add(mission)
        await self.db.commit()
        await self.db.refresh(mission)
        return mission

    async def get_by_id(self, mission_id: int) -> Optional[Mission]:
        result = await self.db.execute(select(Mission).where(Mission.id == mission_id))
        return result.scalar_one_or_none()

    async def get_all(self) -> list[Mission]:
        result = await self.db.execute(select(Mission))
        return list(result.scalars().all())

    async def update(self, mission: Mission) -> Mission:
        await self.db.commit()
        await self.db.refresh(mission)
        return mission

    async def delete(self, mission: Mission) -> None:
        await self.db.delete(mission)
        await self.db.commit()