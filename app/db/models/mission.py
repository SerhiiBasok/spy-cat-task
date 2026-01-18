from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, Index, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.spy_cat import SpyCat
    from app.db.models.target import Target


class Mission(Base):
    __tablename__ = "missions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    cat_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("spy_cats.id", ondelete="SET NULL"), nullable=True
    )
    is_completed: Mapped[bool] = mapped_column(default=False, nullable=False)

    cat: Mapped[Optional["SpyCat"]] = relationship(
        "SpyCat", back_populates="missions", lazy="selectin"
    )
    targets: Mapped[list["Target"]] = relationship(
        "Target", back_populates="mission", lazy="selectin", cascade="all, delete-orphan"
    )

    __table_args__ = (
        # Partial unique index: ensures a cat can only have one active (non-completed) mission
        Index(
            "ix_unique_active_mission_per_cat",
            "cat_id",
            unique=True,
            postgresql_where=(~is_completed),  # WHERE NOT is_completed
        ),
    )

    async def all_targets_completed(self, session: AsyncSession) -> bool:
        """Check if all targets are completed via async query."""
        from app.db.models.target import Target
        result = await session.execute(select(Target).where(Target.mission_id == self.id))
        targets = result.scalars().all()
        if not targets:
            return False
        return all(t.is_completed for t in targets)

    async def update_completion_status(self, session: AsyncSession) -> bool:
        """Update mission completion if all targets done. Returns True if changed."""
        if not self.is_completed and await self.all_targets_completed(session):
            self.is_completed = True
            return True
        return False
