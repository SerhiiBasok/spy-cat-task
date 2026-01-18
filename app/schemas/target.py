from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class TargetBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    country: str = Field(..., min_length=1, max_length=255)
    notes: Optional[str] = None


class TargetCreate(TargetBase):
    pass


class TargetUpdate(BaseModel):
    notes: Optional[str] = None
    is_completed: Optional[bool] = None


class TargetResponse(TargetBase):
    id: int
    mission_id: int
    is_completed: bool

    model_config = ConfigDict(from_attributes=True)