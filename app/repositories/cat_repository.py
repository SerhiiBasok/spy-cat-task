from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import SpyCat


class CatRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, cat: SpyCat) -> SpyCat:
        self.db.add(cat)
        await self.db.commit()
        await self.db.refresh(cat)
        return cat

    async def get_by_id(self, cat_id: int) -> Optional[SpyCat]:
        result = await self.db.execute(select(SpyCat).where(SpyCat.id == cat_id))
        return result.scalar_one_or_none()

    async def get_all(self) -> list[SpyCat]:
        result = await self.db.execute(select(SpyCat))
        return list(result.scalars().all())

    async def update(self, cat: SpyCat) -> SpyCat:
        await self.db.commit()
        await self.db.refresh(cat)
        return cat

    async def delete(self, cat: SpyCat) -> None:
        await self.db.delete(cat)
        await self.db.commit()