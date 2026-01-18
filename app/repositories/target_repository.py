from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Target


class TargetRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, target_id: int) -> Optional[Target]:
        result = await self.db.execute(select(Target).where(Target.id == target_id))
        return result.scalar_one_or_none()

    async def update(self, target: Target) -> Target:
        await self.db.commit()
        await self.db.refresh(target)
        return target

    async def update_without_commit(self, target: Target) -> Target:
        """Stage target for update without committing (for atomic transactions)."""
        self.db.add(target)
        await self.db.flush()
        return target

    async def commit(self) -> None:
        """Commit the current transaction."""
        await self.db.commit()

    async def refresh(self, target: Target) -> None:
        """Refresh target from database."""
        await self.db.refresh(target)