"""Schemas dos favoritos e dos destinos recentes."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

DEFAULT_NAMES = {"home": "Casa", "work": "Trabalho"}


class SavedPlaceCreate(BaseModel):
    kind: Literal["home", "work", "other"] = "other"
    name: str | None = Field(None, max_length=60, description="Obrigatório para 'other'; Casa/Trabalho por padrão")
    label: str | None = Field(None, max_length=255, description="Endereço exibido")
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)

    @field_validator("name")
    @classmethod
    def _strip(cls, v: str | None) -> str | None:
        v = v.strip() if v else None
        return v or None

    def resolved_name(self) -> str | None:
        return self.name or DEFAULT_NAMES.get(self.kind)


class SavedPlaceOut(BaseModel):
    id: int
    kind: str
    name: str
    label: str | None
    latitude: float
    longitude: float
    created_at: datetime


class RecentDestination(BaseModel):
    label: str | None
    latitude: float
    longitude: float
    last_used_at: datetime
