"""Acesso a dados de estacionamentos, incluindo busca por proximidade."""
from typing import Any

from geoalchemy2 import Geography
from sqlalchemy import Select, cast, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.parking_lot import ParkingLot
from app.repositories.region_repository import _point

_FIELDS = ("name", "fee", "price_info", "capacity", "access", "kind", "opening_hours", "source", "osm_id")


class ParkingLotRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _select(self) -> Select:
        return select(
            ParkingLot.id,
            ParkingLot.city_id,
            func.ST_Y(ParkingLot.location).label("latitude"),
            func.ST_X(ParkingLot.location).label("longitude"),
            *(getattr(ParkingLot, f) for f in _FIELDS),
        )

    async def get(self, lot_id: int) -> dict[str, Any] | None:
        row = (await self.session.execute(self._select().where(ParkingLot.id == lot_id))).mappings().first()
        return dict(row) if row else None

    async def list_by_city(self, city_id: int) -> list[dict[str, Any]]:
        stmt = self._select().where(ParkingLot.city_id == city_id).order_by(ParkingLot.id)
        return [dict(r) for r in (await self.session.execute(stmt)).mappings().all()]

    async def nearby(
        self, *, latitude: float, longitude: float, radius_m: float, limit: int
    ) -> list[dict[str, Any]]:
        """Estacionamentos num raio (metros, sobre a superfície da Terra), do mais próximo ao mais distante."""
        here = cast(_point(longitude, latitude), Geography)
        there = cast(ParkingLot.location, Geography)
        distance = func.ST_Distance(there, here)
        stmt = (
            self._select()
            .add_columns(distance.label("distance_m"))
            .where(func.ST_DWithin(there, here, radius_m))
            .order_by(distance)
            .limit(limit)
        )
        return [dict(r) for r in (await self.session.execute(stmt)).mappings().all()]

    async def create(self, *, city_id: int, latitude: float, longitude: float, **fields: Any) -> int:
        stmt = (
            insert(ParkingLot)
            .values(city_id=city_id, location=_point(longitude, latitude), **fields)
            .returning(ParkingLot.id)
        )
        return await self.session.scalar(stmt)

    async def update(self, lot_id: int, *, latitude: float | None = None, longitude: float | None = None,
                     **fields: Any) -> None:
        values = dict(fields)
        if latitude is not None and longitude is not None:
            values["location"] = _point(longitude, latitude)
        if values:
            values["updated_at"] = func.now()
            await self.session.execute(update(ParkingLot).where(ParkingLot.id == lot_id).values(**values))

    async def delete(self, lot_id: int) -> None:
        lot = await self.session.get(ParkingLot, lot_id)
        if lot is not None:
            await self.session.delete(lot)

    async def get_id_by_osm(self, osm_id: str) -> int | None:
        return await self.session.scalar(select(ParkingLot.id).where(ParkingLot.osm_id == osm_id))
