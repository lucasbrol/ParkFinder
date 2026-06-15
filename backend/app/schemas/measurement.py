"""Schemas Pydantic: validam a entrada e definem o formato da saída da API."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class MeasurementCreate(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    status: Literal["free", "occupied"]
    source: Literal["crowdsensing", "satellite"] = "crowdsensing"


class MeasurementOut(BaseModel):
    id: int
    latitude: float
    longitude: float
    status: str
    source: str
    reported_at: datetime
