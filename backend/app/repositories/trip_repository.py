"""Acesso a dados das viagens."""
from datetime import datetime
from typing import Any

from sqlalchemy import Select, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.region import Region
from app.models.trip import Trip, TripStatus
from app.repositories.region_repository import _point

OPEN_STATUSES = (TripStatus.ACTIVE.value, TripStatus.ARRIVED.value)


class TripRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _select(self) -> Select:
        return (
            select(
                Trip.id,
                Trip.user_id,
                Trip.status,
                func.ST_Y(Trip.destination).label("destination_latitude"),
                func.ST_X(Trip.destination).label("destination_longitude"),
                Trip.destination_label,
                Trip.region_id,
                Region.name.label("region_name"),
                Region.city_id,
                Trip.shown_level,
                Trip.shown_index,
                Trip.shown_total,
                Trip.shown_source,
                Trip.started_at,
                Trip.arrived_at,
                Trip.feedback_at,
                Trip.found_spot,
                Trip.record_id,
            )
            .outerjoin(Region, Region.id == Trip.region_id)
        )

    async def get_for_user(self, trip_id: int, user_id: int) -> dict[str, Any] | None:
        stmt = self._select().where(Trip.id == trip_id, Trip.user_id == user_id)
        row = (await self.session.execute(stmt)).mappings().first()
        return dict(row) if row else None

    async def list_for_user(self, user_id: int, *, offset: int, limit: int) -> list[dict[str, Any]]:
        stmt = (
            self._select()
            .where(Trip.user_id == user_id)
            .order_by(Trip.started_at.desc(), Trip.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return [dict(r) for r in (await self.session.execute(stmt)).mappings().all()]

    async def get_open_for_user(self, user_id: int, *, started_after: datetime) -> dict[str, Any] | None:
        stmt = (
            self._select()
            .where(Trip.user_id == user_id, Trip.status.in_(OPEN_STATUSES), Trip.started_at > started_after)
            .order_by(Trip.started_at.desc())
            .limit(1)
        )
        row = (await self.session.execute(stmt)).mappings().first()
        return dict(row) if row else None

    async def cancel_open(self, user_id: int) -> None:
        await self.session.execute(
            update(Trip)
            .where(Trip.user_id == user_id, Trip.status.in_(OPEN_STATUSES))
            .values(status=TripStatus.CANCELLED.value)
        )

    async def create(
        self,
        *,
        user_id: int,
        latitude: float,
        longitude: float,
        label: str | None,
        region_id: int | None,
        shown_level: str | None,
        shown_index: float | None,
        shown_total: int | None,
    ) -> int:
        stmt = (
            insert(Trip)
            .values(
                user_id=user_id,
                destination=_point(longitude, latitude),
                destination_label=label,
                region_id=region_id,
                shown_level=shown_level,
                shown_index=shown_index,
                shown_total=shown_total,
            )
            .returning(Trip.id)
        )
        return await self.session.scalar(stmt)

    async def update(self, trip_id: int, **values: Any) -> None:
        await self.session.execute(update(Trip).where(Trip.id == trip_id).values(**values))
