"""Avaliação das previsões com o resultado real das viagens (para o TCC II).

Cada viagem guarda a chance mostrada (shown_level/shown_index) e o feedback
(found_spot). Com isso calculam-se:
- taxa de feedback (participação);
- taxa de sucesso por classe mostrada (alta/média/baixa/insuficiente);
- escore de Brier, ou seja, a média de (chance mostrada - resultado)^2, considerando
  só as viagens em que uma porcentagem foi exibida (BRIER, 1950).
"""
from datetime import datetime

from pydantic import BaseModel
from sqlalchemy import Float, Integer, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.region import Region
from app.models.trip import Trip, TripStatus
from app.repositories.city_repository import CityRepository
from app.services.classification import AvailabilityLevel
from app.services.errors import NotFoundError


class LevelOutcome(BaseModel):
    shown_level: str
    trips_with_feedback: int
    found_spot: int
    success_rate: float | None


class SourceOutcome(BaseModel):
    """Desempenho por origem da estimativa (agora na zona, no bairro, histórico)."""

    source: str
    trips_with_feedback: int
    success_rate: float | None
    brier_score: float | None
    brier_trips: int


class ModelComparison(BaseModel):
    """Modelo mostrado (cascata) x linha de base do TCC I, nas MESMAS viagens:
    só entram viagens em que os dois modelos tinham uma porcentagem."""

    paired_trips: int
    brier_shown: float | None
    brier_baseline: float | None
    # Viagens em que só a cascata tinha porcentagem (a linha de base mostraria "poucos dados").
    covered_only_by_shown: int


class PredictionEvaluation(BaseModel):
    city_id: int
    since: datetime | None
    until: datetime | None
    trips_total: int
    trips_cancelled: int
    trips_with_feedback: int
    feedback_rate: float | None
    success_rate: float | None
    brier_score: float | None
    brier_trips: int
    by_level: list[LevelOutcome]
    by_source: list[SourceOutcome] = []
    comparison: ModelComparison | None = None


async def evaluate(
    session: AsyncSession, city_id: int, since: datetime | None = None, until: datetime | None = None
) -> PredictionEvaluation:
    if await CityRepository(session).get(city_id) is None:
        raise NotFoundError("cidade não encontrada")

    base = select(Trip).join(Region, Region.id == Trip.region_id).where(Region.city_id == city_id)
    if since is not None:
        base = base.where(Trip.started_at >= since)
    if until is not None:
        base = base.where(Trip.started_at <= until)
    trips = base.subquery()

    # O PostgreSQL não converte boolean direto para float: boolean -> integer -> float.
    found = cast(cast(trips.c.found_spot, Integer), Float)
    completed = trips.c.status == TripStatus.COMPLETED.value
    counts = (
        await session.execute(
            select(
                func.count(),
                func.count().filter(trips.c.status == TripStatus.CANCELLED.value),
                func.count().filter(completed),
                func.avg(found).filter(completed),
            )
        )
    ).one()
    total, cancelled, with_feedback, success = counts

    with_probability = completed & trips.c.shown_index.is_not(None) & (
        trips.c.shown_level != AvailabilityLevel.INSUFFICIENT.value
    )
    brier, brier_n = (
        await session.execute(
            select(
                func.avg(func.power(trips.c.shown_index - found, 2)).filter(with_probability),
                func.count().filter(with_probability),
            )
        )
    ).one()

    level_rows = (
        await session.execute(
            # Só entram viagens com região (join acima); todas têm uma classe mostrada.
            select(
                trips.c.shown_level,
                func.count(),
                func.count().filter(trips.c.found_spot.is_(True)),
            )
            .where(completed)
            .group_by(trips.c.shown_level)
            .order_by(trips.c.shown_level)
        )
    ).all()

    source_rows = (
        await session.execute(
            select(
                trips.c.shown_source,
                func.count(),
                func.avg(found),
                func.avg(func.power(trips.c.shown_index - found, 2)).filter(with_probability),
                func.count().filter(with_probability),
            )
            .where(completed)
            .group_by(trips.c.shown_source)
            .order_by(trips.c.shown_source)
        )
    ).all()

    baseline_ok = trips.c.baseline_index.is_not(None) & (
        trips.c.baseline_level != AvailabilityLevel.INSUFFICIENT.value
    )
    paired = with_probability & baseline_ok
    paired_n, brier_shown, brier_base, only_shown = (
        await session.execute(
            select(
                func.count().filter(paired),
                func.avg(func.power(trips.c.shown_index - found, 2)).filter(paired),
                func.avg(func.power(trips.c.baseline_index - found, 2)).filter(paired),
                func.count().filter(with_probability & ~baseline_ok),
            )
        )
    ).one()

    eligible = total - cancelled
    return PredictionEvaluation(
        by_source=[
            SourceOutcome(
                source=src or "unknown", trips_with_feedback=n, success_rate=float(rate) if rate is not None else None,
                brier_score=float(b) if b is not None else None, brier_trips=bn,
            )
            for src, n, rate, b, bn in source_rows
        ],
        comparison=ModelComparison(
            paired_trips=paired_n,
            brier_shown=float(brier_shown) if brier_shown is not None else None,
            brier_baseline=float(brier_base) if brier_base is not None else None,
            covered_only_by_shown=only_shown,
        ),
        city_id=city_id,
        since=since,
        until=until,
        trips_total=total,
        trips_cancelled=cancelled,
        trips_with_feedback=with_feedback,
        feedback_rate=(with_feedback / eligible) if eligible else None,
        success_rate=float(success) if success is not None else None,
        brier_score=float(brier) if brier is not None else None,
        brier_trips=brier_n,
        by_level=[
            LevelOutcome(
                shown_level=level, trips_with_feedback=n, found_spot=ok, success_rate=(ok / n) if n else None
            )
            for level, n, ok in level_rows
        ],
    )
