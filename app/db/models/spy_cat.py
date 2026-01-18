from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.mission import Mission


class SpyCat(Base):
    __tablename__ = "spy_cats"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    years_of_experience: Mapped[int] = mapped_column(nullable=False)
    breed: Mapped[str] = mapped_column(String(255), nullable=False)
    salary: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    missions: Mapped[list["Mission"]] = relationship(
        "Mission", back_populates="cat", lazy="selectin"
    )

    __table_args__ = (
        CheckConstraint("years_of_experience >= 0", name="check_positive_experience"),
        CheckConstraint("salary >= 0", name="check_positive_salary"),
    )

    @property
    def active_mission(self) -> Optional["Mission"]:
        """Returns the current active (non-completed) mission, if any."""
        for mission in self.missions:
            if not mission.is_completed:
                return mission
        return None

    @property
    def has_active_mission(self) -> bool:
        """Check if cat has an active mission."""
        return self.active_mission is not None
