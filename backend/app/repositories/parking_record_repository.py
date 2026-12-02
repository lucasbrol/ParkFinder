"""Acesso a dados das contribuições, incluindo a contagem por janela temporal."""
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Select, func, insert, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.parking_record import ParkingRecord
from app.models.region import Region
from app.repositories.region_repository import _point
from app.services.weather import Weather


@dataclass(frozen=True)
class VoteCount:
    found_count: int
    not_found_count: int


class ParkingRecordRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        user_id: int,
        region_id: int | None,
        found_spot: bool,
        latitude: float,
        longitude: float,
        accuracy_m: float | None,
        origin: str = "spontaneous",
        recorded_at: datetime | None = None,
        weather: Weather | None = None,
    ) -> tuple[int, datetime]:
        values = {
            "user_id": user_id,
            "region_id": region_id,
            "found_spot": found_spot,
            "location": _point(longitude, latitude),
            "accuracy_m": accuracy_m,
            "origin": origin,
        }
        if weather is not None:
            values.update(
                weather_code=weather.weather_code,
                temperature_c=weather.temperature_c,
                precipitation_mm=weather.precipitation_mm,
            )
        if recorded_at is not None:  # ex.: feedback de viagem datado na chegada
            values["recorded_at"] = recorded_at
        stmt = insert(ParkingRecord).values(**values).returning(ParkingRecord.id, ParkingRecord.recorded_at)
        row = (await self.session.execute(stmt)).one()
        return row.id, row.recorded_at

    def _base_listing(self) -> Select:
        return (
            select(
                ParkingRecord.id,
                func.ST_Y(ParkingRecord.location).label("latitude"),
                func.ST_X(ParkingRecord.location).label("longitude"),
                ParkingRecord.found_spot,
                ParkingRecord.accuracy_m,
                ParkingRecord.origin,
                ParkingRecord.recorded_at,
                ParkingRecord.region_id,
                Region.name.label("region_name"),
                Region.city_id,
                ParkingRecord.user_id,
            )
            .outerjoin(Region, Region.id == ParkingRecord.region_id)
            .order_by(ParkingRecord.recorded_at.desc(), ParkingRecord.id.desc())
        )

    async def search(
        self,
        *,
        user_id: int | None = None,
        city_id: int | None = None,
        region_id: int | None = None,
        since: datetime | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> list[dict]:
        stmt = self._base_listing()
        if user_id is not None:
            stmt = stmt.where(ParkingRecord.user_id == user_id)
        if city_id is not None:
            stmt = stmt.where(Region.city_id == city_id)
        if region_id is not None:
            stmt = stmt.where(ParkingRecord.region_id == region_id)
        if since is not None:
            stmt = stmt.where(ParkingRecord.recorded_at >= since)
        rows = (await self.session.execute(stmt.offset(offset).limit(limit))).mappings().all()
        return [dict(r) for r in rows]

    async def count_votes(
        self,
        *,
        since: datetime,
        until: datetime,
        city_id: int | None = None,
        region_id: int | None = None,
    ) -> dict[int, VoteCount]:
        """Conta respostas sim/não por região no intervalo (since, until].

        Cada usuário conta uma única vez por região na janela: vale a sua
        contribuição mais recente. Isso impede que um único usuário force a
        classificação com envios repetidos.
        """
        voter = func.coalesce(ParkingRecord.user_id, -ParkingRecord.id)
        latest = (
            select(ParkingRecord.region_id.label("region_id"), ParkingRecord.found_spot.label("found_spot"))
            .join(Region, Region.id == ParkingRecord.region_id)
            .where(ParkingRecord.recorded_at > since, ParkingRecord.recorded_at <= until)
            .ext(distinct_on(ParkingRecord.region_id, voter))
            .order_by(ParkingRecord.region_id, voter, ParkingRecord.recorded_at.desc(), ParkingRecord.id.desc())
        )
        if city_id is not None:
            latest = latest.where(Region.city_id == city_id)
        if region_id is not None:
            latest = latest.where(ParkingRecord.region_id == region_id)
        latest = latest.subquery()

        stmt = select(
            latest.c.region_id,
            func.count().filter(latest.c.found_spot.is_(True)).label("found"),
            func.count().filter(latest.c.found_spot.is_(False)).label("not_found"),
        ).group_by(latest.c.region_id)
        rows = (await self.session.execute(stmt)).all()
        return {r.region_id: VoteCount(r.found, r.not_found) for r in rows}

    async def latest_votes(
        self,
        *,
        since: datetime,
        until: datetime,
        city_id: int | None = None,
        region_ids: list[int] | None = None,
    ) -> list[tuple[int, int, bool, datetime]]:
        """(region_id, votante, found_spot, recorded_at): o voto mais recente de cada
        pessoa em cada região no intervalo (since, until]. Usado pela estimativa em cascata,
        que precisa da hora de cada voto para o peso pelo tempo."""
        voter = func.coalesce(ParkingRecord.user_id, -ParkingRecord.id)
        stmt = (
            select(ParkingRecord.region_id, voter.label("voter"), ParkingRecord.found_spot, ParkingRecord.recorded_at)
            .join(Region, Region.id == ParkingRecord.region_id)
            .where(ParkingRecord.recorded_at > since, ParkingRecord.recorded_at <= until)
            .ext(distinct_on(ParkingRecord.region_id, voter))
            .order_by(ParkingRecord.region_id, voter, ParkingRecord.recorded_at.desc(), ParkingRecord.id.desc())
        )
        if city_id is not None:
            stmt = stmt.where(Region.city_id == city_id)
        if region_ids is not None:
            stmt = stmt.where(ParkingRecord.region_id.in_(region_ids))
        return [tuple(r) for r in (await self.session.execute(stmt)).all()]

    async def history_votes(
        self, *, city_id: int, since: datetime, until: datetime, local_hours: list[int], tz: str
    ) -> list[tuple[int, int, bool, datetime]]:
        """Contribuições antigas da cidade nas horas locais pedidas (ex.: 17, 18 e 19 h).

        A seleção por tipo de dia e a deduplicação por pessoa e dia ficam no serviço,
        porque dependem do calendário (feriados e férias)."""
        voter = func.coalesce(ParkingRecord.user_id, -ParkingRecord.id)
        local_hour = func.extract("hour", func.timezone(tz, ParkingRecord.recorded_at))
        stmt = (
            select(ParkingRecord.region_id, voter.label("voter"), ParkingRecord.found_spot, ParkingRecord.recorded_at)
            .join(Region, Region.id == ParkingRecord.region_id)
            .where(
                Region.city_id == city_id,
                ParkingRecord.recorded_at > since,
                ParkingRecord.recorded_at <= until,
                local_hour.in_(local_hours),
            )
        )
        return [tuple(r) for r in (await self.session.execute(stmt)).all()]

    async def city_summary(self, *, city_id: int, since_24h: datetime) -> tuple[int, int]:
        """(registros nas últimas 24 h, contribuintes distintos) da cidade."""
        stmt = (
            select(
                func.count().filter(ParkingRecord.recorded_at >= since_24h),
                func.count(func.distinct(ParkingRecord.user_id)),
            )
            .join(Region, Region.id == ParkingRecord.region_id)
            .where(Region.city_id == city_id)
        )
        last_24h, contributors = (await self.session.execute(stmt)).one()
        return last_24h, contributors

    async def count_per_region(self, *, city_id: int) -> list[tuple[int, str, int]]:
        stmt = (
            select(Region.id, Region.name, func.count(ParkingRecord.id))
            .outerjoin(ParkingRecord, ParkingRecord.region_id == Region.id)
            .where(Region.city_id == city_id)
            .group_by(Region.id, Region.name)
            .order_by(Region.name)
        )
        return [tuple(r) for r in (await self.session.execute(stmt)).all()]
