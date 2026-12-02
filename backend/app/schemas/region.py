"""Schemas de região. A geometria trafega em GeoJSON (RFC 7946, WGS84)."""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from shapely.geometry import shape


class RegionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    source: str | None = Field(None, max_length=255)
    geometry: dict[str, Any] = Field(..., description="GeoJSON Polygon ou MultiPolygon em WGS84")
    kind: Literal["bairro", "polo"] | None = None
    parent_id: int | None = Field(None, description="Bairro ao qual o polo pertence")

    @field_validator("geometry")
    @classmethod
    def _valid_polygon(cls, v: dict[str, Any]) -> dict[str, Any]:
        try:
            geom = shape(v)
        except Exception as exc:  # GeoJSON malformado
            raise ValueError(f"GeoJSON inválido: {exc}") from exc
        if geom.geom_type not in ("Polygon", "MultiPolygon"):
            raise ValueError("a geometria deve ser Polygon ou MultiPolygon")
        if geom.is_empty or not geom.is_valid:
            raise ValueError("polígono vazio ou inválido (ex.: auto-interseção)")
        minx, miny, maxx, maxy = geom.bounds
        if not (-180 <= minx <= maxx <= 180 and -90 <= miny <= maxy <= 90):
            raise ValueError("coordenadas fora de WGS84 (lon/lat)")
        return v


class RegionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    city_id: int
    name: str
    source: str | None
    kind: str | None = None
    parent_id: int | None = None


class RegionProperties(RegionOut):
    pass


class RegionFeature(BaseModel):
    type: Literal["Feature"] = "Feature"
    geometry: dict[str, Any]
    properties: RegionProperties


class RegionCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[RegionFeature]
