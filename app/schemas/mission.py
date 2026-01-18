from typing import Optional

from pydantic import BaseModel, Field, ConfigDict, field_validator

from app.schemas.target import TargetCreate, TargetResponse


class MissionCreate(BaseModel):
    targets: list[TargetCreate] = Field(..., min_length=1, max_length=3)

    @field_validator("targets")
    @classmethod
    def validate_target_names_unique(cls, v: list[TargetCreate]) -> list[TargetCreate]:
        names = [target.name for target in v]
        if len(names) != len(set(names)):
            raise ValueError("Target names must be unique within a mission")
        return v


class MissionAssign(BaseModel):
    cat_id: int


class MissionResponse(BaseModel):
    id: int
    cat_id: Optional[int] = None
    is_completed: bool
    targets: list[TargetResponse]

    model_config = ConfigDict(from_attributes=True)