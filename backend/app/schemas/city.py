"""Schemas de cidade."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CityBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    state: str = Field(..., pattern=r"^[A-Za-z]{2}$", description="Sigla da UF, ex.: MG")
    country: str = Field("Brasil", max_length=60)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class CityCreate(CityBase):
    pass


class CityUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=120)
    state: str | None = Field(None, pattern=r"^[A-Za-z]{2}$")
    country: str | None = Field(None, max_length=60)
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)


class CityOut(CityBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
