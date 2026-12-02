"""Acesso a dados de regiões, incluindo as operações espaciais do PostGIS."""
import json
from typing import Any

from sqlalchemy import func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.region import Region


def _point(longitude: float, latitude: float):
    """Ponto WGS84. Atenção: PostGIS usa a ordem (longitude, latitude)."""
    return func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326)


def _geom(geometry: dict[str, Any]):
    return func.ST_Multi(func.ST_SetSRID(func.ST_GeomFromGeoJSON(json.dumps(geometry)), 4326))


class RegionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, region_id: int) -> Region | None:
        return await self.session.get(Region, region_id)

    async def list_with_geojson(
        self, *, city_id: int | None = None, region_id: int | None = None, with_geometry: bool = True
    ) -> list[tuple[Region, dict[str, Any] | None]]:
        """Regiões com a geometria em GeoJSON (5 casas decimais, ~1 m), ou sem ela.

        Sem geometria a resposta fica dezenas de vezes menor: o app baixa os
        polígonos uma vez e depois só atualiza os níveis de disponibilidade.
        """
        if with_geometry:
            stmt = select(Region, func.ST_AsGeoJSON(Region.geometry, 5).label("geojson"))
        else:
            stmt = select(Region)
        stmt = stmt.order_by(Region.name)
        if city_id is not None:
            stmt = stmt.where(Region.city_id == city_id)
        if region_id is not None:
            stmt = stmt.where(Region.id == region_id)
        rows = (await self.session.execute(stmt)).all()
        if not with_geometry:
            return [(row[0], None) for row in rows]
        return [(region, json.loads(geojson)) for region, geojson in rows]

    async def create(
        self,
        *,
        city_id: int,
        name: str,
        geometry: dict[str, Any],
        source: str | None = None,
        kind: str | None = None,
        parent_id: int | None = None,
    ) -> Region:
        stmt = (
            insert(Region)
            .values(city_id=city_id, name=name, source=source, geometry=_geom(geometry), kind=kind,
                    parent_id=parent_id)
            .returning(Region.id)
        )
        region_id = await self.session.scalar(stmt)
        return await self.session.get(Region, region_id)

    async def update(self, region_id: int, **values: Any) -> None:
        """Atualiza a região mantendo o id (o histórico de contribuições continua ligado a ela)."""
        if "geometry" in values:
            values["geometry"] = _geom(values["geometry"])
        await self.session.execute(update(Region).where(Region.id == region_id).values(**values))

    async def delete(self, region: Region) -> None:
        await self.session.delete(region)

    async def find_containing(self, *, latitude: float, longitude: float) -> Region | None:
        """Associação espacial (Seção 4.5): região cujo polígono contém o ponto.

        Se houver sobreposição, escolhe a menor região (mais específica).
        """
        stmt = (
            select(Region)
            .where(func.ST_Contains(Region.geometry, _point(longitude, latitude)))
            .order_by(func.ST_Area(Region.geometry))
            .limit(1)
        )
        return await self.session.scalar(stmt)
