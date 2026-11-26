"""Schemas de estacionamento."""
from typing import Literal

from pydantic import BaseModel, Field


class ParkingLotFields(BaseModel):
    name: str | None = Field(None, max_length=120)
    fee: bool | None = Field(None, description="True = pago, False = gratuito, nulo = desconhecido")
    price_info: str | None = Field(None, max_length=120, description='Texto livre, ex.: "R$ 5,00/hora"')
    capacity: int | None = Field(None, ge=0, le=100_000)
    access: str | None = Field(None, max_length=30, description="public, customers, private...")
    kind: str | None = Field(None, max_length=30, description="surface, multi-storey, street_side...")
    opening_hours: str | None = Field(None, max_length=255)


class ParkingLotCreate(ParkingLotFields):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    source: Literal["osm", "levantamento"] = "levantamento"


class ParkingLotUpdate(ParkingLotFields):
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    source: Literal["osm", "levantamento"] | None = None


class ParkingLotOut(ParkingLotFields):
    id: int
    city_id: int
    latitude: float
    longitude: float
    source: str
    osm_id: str | None
    distance_m: float | None = Field(None, description="Distância até o ponto consultado (quando houver)")
