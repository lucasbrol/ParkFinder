"""Acesso aos favoritos e aos destinos recentes do usuário."""
from typing import Any

from sqlalchemy import Numeric, case, cast, delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.saved_place import SavedPlace
from app.models.trip import Trip
from app.repositories.region_repository import _point


class SavedPlaceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _select(self):
        return select(
            SavedPlace.id,
            SavedPlace.kind,
            SavedPlace.name,
            SavedPlace.label,
            func.ST_Y(SavedPlace.location).label("latitude"),
            func.ST_X(SavedPlace.location).label("longitude"),
            SavedPlace.created_at,
        )

    async def list_for_user(self, user_id: int) -> list[dict[str, Any]]:
        # Casa e Trabalho primeiro, depois os outros por ordem de criação.
        order = case((SavedPlace.kind == "home", 0), (SavedPlace.kind == "work", 1), else_=2)
        stmt = self._select().where(SavedPlace.user_id == user_id).order_by(order, SavedPlace.created_at)
        return [dict(r) for r in (await self.session.execute(stmt)).mappings().all()]

    async def count_for_user(self, user_id: int) -> int:
        return await self.session.scalar(select(func.count()).where(SavedPlace.user_id == user_id))

    async def create(
        self, *, user_id: int, kind: str, name: str, label: str | None, latitude: float, longitude: float
    ) -> int:
        if kind in ("home", "work"):  # só uma Casa e um Trabalho: o novo substitui o antigo
            await self.session.execute(
                delete(SavedPlace).where(SavedPlace.user_id == user_id, SavedPlace.kind == kind)
            )
        stmt = (
            insert(SavedPlace)
            .values(user_id=user_id, kind=kind, name=name, label=label, location=_point(longitude, latitude))
            .returning(SavedPlace.id)
        )
        return await self.session.scalar(stmt)

    async def get(self, place_id: int, user_id: int) -> dict[str, Any] | None:
        stmt = self._select().where(SavedPlace.id == place_id, SavedPlace.user_id == user_id)
        row = (await self.session.execute(stmt)).mappings().first()
        return dict(row) if row else None

    async def delete(self, place_id: int, user_id: int) -> bool:
        result = await self.session.execute(
            delete(SavedPlace).where(SavedPlace.id == place_id, SavedPlace.user_id == user_id)
        )
        return result.rowcount > 0

    async def recent_destinations(self, user_id: int, *, limit: int = 8) -> list[dict[str, Any]]:
        """Últimos destinos distintos (iguais até ~10 m contam uma vez), do mais recente ao mais antigo."""
        lat = func.ST_Y(Trip.destination)
        lon = func.ST_X(Trip.destination)
        key = (func.round(cast(lat, Numeric), 4), func.round(cast(lon, Numeric), 4))
        ranked = (
            select(
                Trip.destination_label.label("label"),
                lat.label("latitude"),
                lon.label("longitude"),
                Trip.started_at.label("last_used_at"),
                func.row_number().over(partition_by=key, order_by=Trip.started_at.desc()).label("rn"),
            )
            .where(Trip.user_id == user_id)
            .subquery()
        )
        stmt = (
            select(ranked.c.label, ranked.c.latitude, ranked.c.longitude, ranked.c.last_used_at)
            .where(ranked.c.rn == 1)
            .order_by(ranked.c.last_used_at.desc())
            .limit(limit)
        )
        return [dict(r) for r in (await self.session.execute(stmt)).mappings().all()]
