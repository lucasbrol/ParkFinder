"""Schemas dos reportes ("Reportar algo")."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

ReportKind = Literal["road_closed", "event", "enforcement", "lot_closed", "other"]


class ReportCreate(BaseModel):
    kind: ReportKind
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    note: str | None = Field(None, max_length=140, description="Detalhe opcional (ex.: 'feira na praça')")

    @field_validator("note")
    @classmethod
    def _strip(cls, v: str | None) -> str | None:
        v = v.strip() if v else None
        return v or None


class ReportVoteIn(BaseModel):
    still_there: bool = Field(..., description="Resposta a 'ainda está aí?'")


class ReportOut(BaseModel):
    id: int
    city_id: int
    region_id: int | None
    kind: str
    note: str | None
    latitude: float
    longitude: float
    confirmations: int
    denials: int
    created_at: datetime
    expires_at: datetime
    mine: bool
    my_vote: bool | None
    merged: bool = Field(False, description="True se o reporte enviado virou confirmação de um igual já existente")
