from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class CatBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    years_of_experience: int = Field(..., ge=0)
    breed: str = Field(..., min_length=1, max_length=255)
    salary: Decimal = Field(..., ge=0, decimal_places=2)


class CatCreate(CatBase):
    pass


class CatUpdate(BaseModel):
    salary: Decimal = Field(..., ge=0, decimal_places=2)


class CatResponse(CatBase):
    id: int

    model_config = ConfigDict(from_attributes=True)