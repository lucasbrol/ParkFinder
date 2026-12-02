"""Acesso aos reportes de eventos temporários."""
from datetime import datetime
from typing import Any

from sqlalchemy import Select, false, func, insert, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.report import Report, ReportVote
from app.repositories.region_repository import _point


class ReportRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _select(self, user_id: int | None) -> Select:
        my_vote = (
            select(ReportVote.still_there)
            .where(ReportVote.report_id == Report.id, ReportVote.user_id == user_id)
            .scalar_subquery()
        )
        return select(
            Report.id,
            Report.city_id,
            Report.region_id,
            Report.kind,
            Report.note,
            func.ST_Y(Report.location).label("latitude"),
            func.ST_X(Report.location).label("longitude"),
            Report.confirmations,
            Report.denials,
            Report.created_at,
            Report.expires_at,
            func.coalesce(Report.user_id == user_id, false()).label("mine"),
            my_vote.label("my_vote"),
        )

    async def get(self, report_id: int, *, user_id: int | None = None) -> dict[str, Any] | None:
        row = (await self.session.execute(self._select(user_id).where(Report.id == report_id))).mappings().first()
        return dict(row) if row else None

    async def get_model(self, report_id: int) -> Report | None:
        return await self.session.get(Report, report_id)

    async def active_for_city(self, city_id: int, *, now: datetime, user_id: int | None = None) -> list[dict[str, Any]]:
        stmt = (
            self._select(user_id)
            .where(Report.city_id == city_id, Report.expires_at > now)
            .order_by(Report.created_at.desc())
        )
        return [dict(r) for r in (await self.session.execute(stmt)).mappings().all()]

    async def active_counts_by_region(self, city_id: int, *, now: datetime) -> dict[int, dict[str, int]]:
        """{region_id: {kind: quantidade}} dos reportes ativos da cidade."""
        stmt = (
            select(Report.region_id, Report.kind, func.count())
            .where(
                Report.city_id == city_id,
                Report.created_at <= now,
                Report.expires_at > now,
                Report.region_id.is_not(None),
            )
            .group_by(Report.region_id, Report.kind)
        )
        out: dict[int, dict[str, int]] = {}
        for region_id, kind, n in (await self.session.execute(stmt)).all():
            out.setdefault(region_id, {})[kind] = n
        return out

    async def find_similar_active(
        self, *, kind: str, latitude: float, longitude: float, radius_m: float, now: datetime
    ) -> int | None:
        """Reporte ativo do mesmo tipo a até `radius_m` metros (evita duplicatas)."""
        stmt = (
            select(Report.id)
            .where(
                Report.kind == kind,
                Report.expires_at > now,
                func.ST_DWithin(
                    func.Geography(Report.location), func.Geography(_point(longitude, latitude)), radius_m
                ),
            )
            .order_by(Report.created_at.desc())
            .limit(1)
        )
        return await self.session.scalar(stmt)

    async def count_by_user_since(self, user_id: int, since: datetime) -> int:
        return await self.session.scalar(
            select(func.count()).where(Report.user_id == user_id, Report.created_at > since)
        )

    async def create(self, **values: Any) -> int:
        lat, lon = values.pop("latitude"), values.pop("longitude")
        stmt = insert(Report).values(**values, location=_point(lon, lat)).returning(Report.id)
        return await self.session.scalar(stmt)

    async def add_vote(self, *, report_id: int, user_id: int, still_there: bool) -> bool:
        """Registra o voto. False se a pessoa já tinha votado neste reporte."""
        stmt = (
            pg_insert(ReportVote)
            .values(report_id=report_id, user_id=user_id, still_there=still_there)
            .on_conflict_do_nothing(constraint="uq_report_votes_report_user")
            .returning(ReportVote.id)
        )
        return (await self.session.scalar(stmt)) is not None

    async def update(self, report_id: int, **values: Any) -> None:
        await self.session.execute(update(Report).where(Report.id == report_id).values(**values))
