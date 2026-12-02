"""Schemas da classificação de disponibilidade e das estatísticas."""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.services.classification import AvailabilityLevel


class AvailabilityProperties(BaseModel):
    region_id: int
    region_name: str
    level: AvailabilityLevel
    availability_index: float | None
    # Contribuições da própria região na janela (um voto por pessoa).
    found_count: int
    not_found_count: int
    total: int
    # De onde veio a estimativa: live_zone (agora, nesta zona), live_area (agora, no
    # bairro), history (mesmo tipo de dia e horário) ou none (poucos dados).
    source: str = "live_zone"
    confidence: str = Field("medium", description="high, medium, low ou none")
    effective_total: float | None = Field(None, description="Soma dos pesos pelo tempo dos votos usados")
    history_total: int = 0
    # O que o modelo original do TCC I mostraria (para comparação).
    baseline_level: AvailabilityLevel | None = None
    baseline_index: float | None = None
    adjusted_by_reports: bool = False
    alerts: dict[str, int] = Field(default_factory=dict, description="Reportes ativos na região, por tipo")


class AvailabilityFeature(BaseModel):
    type: Literal["Feature"] = "Feature"
    geometry: dict[str, Any] | None
    properties: AvailabilityProperties


class AvailabilityCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    city_id: int
    evaluated_at: datetime
    window_minutes: int
    min_contributions: int
    high_threshold: float
    medium_threshold: float
    model: str = "baseline"
    day_type: str | None = Field(None, description="weekday, weekday_vacation, saturday ou sunday_holiday")
    day_type_label: str | None = None
    holiday_name: str | None = None
    local_hour: int | None = None
    features: list[AvailabilityFeature]


class RegionRecordCount(BaseModel):
    region_id: int
    region_name: str
    total_records: int


class CityStatistics(BaseModel):
    city_id: int
    total_records: int
    last_update: datetime | None
    records_last_24h: int
    contributors: int
    per_region: list[RegionRecordCount]
