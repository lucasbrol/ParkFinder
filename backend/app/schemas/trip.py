"""Schemas do fluxo de viagem."""
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.availability import AvailabilityFeature
from app.schemas.parking_lot import ParkingLotOut


class TripCreate(BaseModel):
    latitude: float = Field(..., ge=-90, le=90, description="Destino escolhido")
    longitude: float = Field(..., ge=-180, le=180)
    label: str | None = Field(None, max_length=255, description="Endereço ou nome do destino, para exibição")


class TripArrival(BaseModel):
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)


class TripFeedback(BaseModel):
    found_spot: bool = Field(..., description="True se conseguiu estacionar")
    latitude: float | None = Field(None, ge=-90, le=90, description="GPS no momento da resposta (opcional)")
    longitude: float | None = Field(None, ge=-180, le=180)
    accuracy_m: float | None = Field(None, ge=0, le=10_000)


class TripOut(BaseModel):
    id: int
    status: str
    destination_latitude: float
    destination_longitude: float
    destination_label: str | None
    region_id: int | None
    region_name: str | None
    shown_level: str | None
    shown_index: float | None
    shown_total: int | None
    shown_source: str | None = None
    started_at: datetime
    arrived_at: datetime | None
    feedback_at: datetime | None
    feedback_deadline: datetime
    found_spot: bool | None
    record_id: int | None


class TripStartOut(TripOut):
    """Resposta ao iniciar a viagem: a chance no destino e os estacionamentos próximos."""

    availability: AvailabilityFeature | None = Field(
        None, description="Disponibilidade da região do destino; nulo se o destino está fora das regiões"
    )
    nearby_parking_lots: list[ParkingLotOut]
