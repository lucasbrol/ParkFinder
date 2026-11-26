"""Schemas das contribuições colaborativas."""
from datetime import datetime

from pydantic import BaseModel, Field


class ParkingRecordCreate(BaseModel):
    """Enviado pelo app: a resposta binária e a posição do GPS.

    Data e hora são definidas pelo servidor no momento do registro.
    """

    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    found_spot: bool = Field(..., description="True se o usuário encontrou vaga")
    accuracy_m: float | None = Field(None, ge=0, le=10_000, description="Precisão do GPS em metros")


class ParkingRecordOut(BaseModel):
    id: int
    latitude: float
    longitude: float
    found_spot: bool
    accuracy_m: float | None
    origin: str = "spontaneous"
    recorded_at: datetime
    region_id: int | None
    region_name: str | None
    city_id: int | None


class ParkingRecordAdminOut(ParkingRecordOut):
    user_id: int | None
