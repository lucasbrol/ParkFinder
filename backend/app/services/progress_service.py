"""Incentivos à participação (Seção 3.2 do FONTES.md: Jaimes et al., 2015).

Regras:
- 10 pontos por feedback de viagem e 5 por contribuição espontânea, contando
  no máximo uma vez por região a cada hora (enviar várias vezes não rende mais).
- Nível pela pontuação acumulada.
- Conquistas por marcos de participação.
- Sequência: dias seguidos (no fuso da cidade) com pelo menos uma contribuição.
- Impacto: viagens de OUTROS motoristas para uma região em até uma janela
  depois de uma contribuição sua lá ("motoristas ajudados").
"""
from dataclasses import dataclass
from datetime import date, timedelta

from pydantic import BaseModel
from sqlalchemy import Date, cast, exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.parking_record import ParkingRecord
from app.models.region import Region
from app.models.trip import Trip
from app.models.user import User

POINTS = {"trip": 10, "spontaneous": 5}

LEVELS = [
    (0, "Iniciante"),
    (50, "Colaborador"),
    (150, "Parceiro das vagas"),
    (400, "Guardião das vagas"),
    (1000, "Lenda do estacionamento"),
]


class Badge(BaseModel):
    code: str
    title: str
    description: str
    achieved: bool
    current: int
    target: int


class Progress(BaseModel):
    points: int
    level: str
    level_floor: int
    next_level: str | None
    next_level_points: int | None
    contributions: int
    trip_feedbacks: int
    streak_days: int
    helped_drivers: int
    helped_drivers_today: int
    badges: list[Badge]


@dataclass
class _Counts:
    trip_units: int
    spontaneous_units: int
    contributions: int
    trip_feedbacks: int
    top_region: str | None
    top_region_count: int


def level_for(points: int) -> tuple[int, str, str | None, int | None]:
    current = LEVELS[0]
    nxt = None
    for i, (floor, name) in enumerate(LEVELS):
        if points >= floor:
            current = (floor, name)
            nxt = LEVELS[i + 1] if i + 1 < len(LEVELS) else None
    return current[0], current[1], (nxt[1] if nxt else None), (nxt[0] if nxt else None)


def streak_from(days: list[date], today: date) -> int:
    """Dias consecutivos com contribuição terminando hoje (ou ontem, se ainda não contribuiu hoje)."""
    have = set(days)
    cursor = today if today in have else today - timedelta(days=1)
    streak = 0
    while cursor in have:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def _local_date(column):
    return cast(func.timezone(settings.TIMEZONE, column), Date)


async def _counts(session: AsyncSession, user_id: int) -> _Counts:
    hour = func.date_trunc("hour", ParkingRecord.recorded_at)
    units = (
        select(ParkingRecord.origin, ParkingRecord.region_id, hour.label("h"))
        .where(ParkingRecord.user_id == user_id, ParkingRecord.region_id.is_not(None))
        .distinct()
        .subquery()
    )
    unit_rows = (await session.execute(select(units.c.origin, func.count()).group_by(units.c.origin))).all()
    by_origin = dict(unit_rows)

    totals = (
        await session.execute(
            select(
                func.count(),
                func.count().filter(ParkingRecord.origin == "trip"),
            ).where(ParkingRecord.user_id == user_id)
        )
    ).one()

    top = (
        await session.execute(
            select(Region.name, func.count())
            .join(ParkingRecord, ParkingRecord.region_id == Region.id)
            .where(ParkingRecord.user_id == user_id)
            .group_by(Region.name)
            .order_by(func.count().desc(), Region.name)
            .limit(1)
        )
    ).first()

    return _Counts(
        trip_units=by_origin.get("trip", 0),
        spontaneous_units=by_origin.get("spontaneous", 0),
        contributions=totals[0],
        trip_feedbacks=totals[1],
        top_region=top[0] if top else None,
        top_region_count=top[1] if top else 0,
    )


async def _streak(session: AsyncSession, user_id: int) -> int:
    day = _local_date(ParkingRecord.recorded_at)
    days = (
        await session.scalars(
            select(day).distinct().where(ParkingRecord.user_id == user_id).order_by(day.desc()).limit(400)
        )
    ).all()
    today = await session.scalar(select(_local_date(func.now())))
    return streak_from(list(days), today)


async def _helped(session: AsyncSession, user_id: int) -> tuple[int, int]:
    window = timedelta(minutes=settings.AVAILABILITY_WINDOW_MINUTES)
    helped_by_me = exists().where(
        ParkingRecord.user_id == user_id,
        ParkingRecord.region_id == Trip.region_id,
        Trip.started_at > ParkingRecord.recorded_at,
        Trip.started_at <= ParkingRecord.recorded_at + window,
    )
    is_today = _local_date(Trip.started_at) == _local_date(func.now())
    row = (
        await session.execute(
            select(
                func.count(),
                func.count().filter(is_today),
            ).where(
                Trip.region_id.is_not(None),
                (Trip.user_id.is_(None)) | (Trip.user_id != user_id),
                helped_by_me,
            )
        )
    ).one()
    return row[0], row[1]


def _badges(c: _Counts, streak: int) -> list[Badge]:
    def badge(code, title, description, current, target):
        return Badge(code=code, title=title, description=description,
                     achieved=current >= target, current=min(current, target), target=target)

    guardian_title = f"Guardião de {c.top_region}" if c.top_region else "Guardião de uma região"
    return [
        badge("primeira_contribuicao", "Primeira contribuição", "Envie sua primeira informação de vaga.",
              c.contributions, 1),
        badge("feedbacks_10", "Motorista parceiro", "Dê 10 feedbacks ao chegar ao destino.", c.trip_feedbacks, 10),
        badge("contribuicoes_50", "Sensor humano", "Faça 50 contribuições.", c.contributions, 50),
        badge("guardiao_regiao", guardian_title, "Contribua 20 vezes na mesma região.", c.top_region_count, 20),
        badge("sequencia_7", "Uma semana ajudando", "Contribua 7 dias seguidos.", streak, 7),
    ]


async def user_progress(session: AsyncSession, user: User) -> Progress:
    c = await _counts(session, user.id)
    streak = await _streak(session, user.id)
    helped, helped_today = await _helped(session, user.id)
    points = POINTS["trip"] * c.trip_units + POINTS["spontaneous"] * c.spontaneous_units
    floor, name, next_name, next_points = level_for(points)
    return Progress(
        points=points,
        level=name,
        level_floor=floor,
        next_level=next_name,
        next_level_points=next_points,
        contributions=c.contributions,
        trip_feedbacks=c.trip_feedbacks,
        streak_days=streak,
        helped_drivers=helped,
        helped_drivers_today=helped_today,
        badges=_badges(c, streak),
    )
