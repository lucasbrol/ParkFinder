"""Schemas da classificação de disponibilidade e das estatísticas."""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

from app.services.classification import AvailabilityLevel


class AvailabilityProperties(BaseModel):
    region_id: int
    region_name: str
    level: AvailabilityLevel
    availability_index: float | None
    found_count: int
    not_found_count: int
    total: int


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
