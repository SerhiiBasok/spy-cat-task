from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.mission import Mission


class Target(Base):
    __tablename__ = "targets"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    mission_id: Mapped[int] = mapped_column(
        ForeignKey("missions.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str] = mapped_column(String(255), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_completed: Mapped[bool] = mapped_column(default=False, nullable=False)

    mission: Mapped["Mission"] = relationship(
        "Mission", back_populates="targets", lazy="selectin"
    )

    @property
    def notes_editable(self) -> bool:
        """
        Notes can only be edited if:
        - target is not completed AND
        - parent mission is not completed
        """
        return not self.is_completed and not self.mission.is_completed

    def set_notes(self, value: Optional[str]) -> None:
        """
        Set notes with validation.
        Raises ValueError if notes are not editable.
        """
        if not self.notes_editable:
            raise ValueError(
                "Cannot update notes: target or mission is already completed"
            )
        self.notes = value