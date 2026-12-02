"""Cálculo da disponibilidade por região e das estatísticas da cidade.

Dois modelos (parâmetro `model`):
- "baseline": a classificação da Seção 4.6 do TCC I (janela de 1 h, mínimo de 5).
- "cascade": a mitigação do cold start (app/services/coldstart.py): zona -> bairro
  -> histórico do mesmo tipo de dia e horário, com peso pelo tempo e suavização.
"""
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.repositories.city_repository import CityRepository
from app.repositories.parking_record_repository import ParkingRecordRepository
from app.repositories.region_repository import RegionRepository
from app.repositories.report_repository import ReportRepository
from app.schemas.availability import (
    AvailabilityCollection,
    AvailabilityFeature,
    AvailabilityProperties,
    CityStatistics,
    RegionRecordCount,
)
from app.services import coldstart
from app.services.calendar import DAY_TYPE_LABELS, CityCalendar, load_city_calendar
from app.services.classification import AvailabilityLevel, ClassificationParams
from app.services.errors import NotFoundError

# Cache do histórico: muda pouco de um minuto para o outro e a consulta é a mais pesada.
_history_cache: dict[tuple, tuple[float, dict[int, coldstart.HistoryCount]]] = {}


def clear_history_cache() -> None:
    _history_cache.clear()


def cascade_params() -> coldstart.CascadeParams:
    return coldstart.CascadeParams(
        half_life_minutes=settings.DECAY_HALF_LIFE_MINUTES,
        history_min=settings.HISTORY_MIN_CONTRIBUTIONS,
        prior_strength=settings.PRIOR_STRENGTH,
        report_event_factor=settings.REPORT_EVENT_FACTOR,
    )


async def _history(
    session: AsyncSession, city_id: int, until: datetime, params: ClassificationParams, cal: CityCalendar
) -> dict[int, coldstart.HistoryCount]:
    """Contagens históricas por região no mesmo tipo de dia e na mesma faixa de horário.

    Considera as últimas HISTORY_WEEKS semanas, até o início da janela atual, e as
    horas locais h-1, h e h+1. Cada pessoa conta uma vez por região por dia.
    Em dia útil de férias, se a região tiver pouco histórico de férias, usa o de
    dias úteis comuns.
    """
    tz = ZoneInfo(settings.TIMEZONE)
    local = until.astimezone(tz)
    today_type = cal.day_type(local.date())
    key = (city_id, local.date(), local.hour, params.window_minutes)
    cached = _history_cache.get(key)
    if cached and time.monotonic() - cached[0] < settings.HISTORY_CACHE_SECONDS:
        return cached[1]

    span = settings.HISTORY_HOUR_SPAN
    hours = sorted({(local.hour + d) % 24 for d in range(-span, span + 1)})
    rows = await ParkingRecordRepository(session).history_votes(
        city_id=city_id,
        since=until - timedelta(weeks=settings.HISTORY_WEEKS),
        until=until - timedelta(minutes=params.window_minutes),
        local_hours=hours,
        tz=settings.TIMEZONE,
    )
    # (tipo de dia) -> (região, pessoa, dia) -> (hora, encontrou): fica o voto mais recente.
    latest: dict[str, dict[tuple, tuple[datetime, bool]]] = defaultdict(dict)
    for region_id, voter, found, recorded_at in rows:
        day = recorded_at.astimezone(tz).date()
        k = (region_id, voter, day)
        bucket = latest[cal.day_type(day)]
        if k not in bucket or recorded_at > bucket[k][0]:
            bucket[k] = (recorded_at, found)

    def counts(day_type: str) -> dict[int, coldstart.HistoryCount]:
        acc: dict[int, list[int]] = defaultdict(lambda: [0, 0])
        for (region_id, _, _), (_, found) in latest[day_type].items():
            acc[region_id][1] += 1
            acc[region_id][0] += int(found)
        return {r: coldstart.HistoryCount(f, t) for r, (f, t) in acc.items()}

    result = counts(today_type)
    if today_type == "weekday_vacation":
        for region_id, hc in counts("weekday").items():
            if result.get(region_id, coldstart.HistoryCount(0, 0)).total < settings.HISTORY_MIN_CONTRIBUTIONS:
                result[region_id] = hc
    _history_cache[key] = (time.monotonic(), result)
    return result


async def city_availability(
    session: AsyncSession,
    city_id: int,
    params: ClassificationParams,
    as_of: datetime | None = None,
    region_id: int | None = None,
    with_geometry: bool = True,
) -> AvailabilityCollection:
    """Classifica cada região da cidade na janela (as_of - janela, as_of].

    `as_of` permite reconstruir a classificação de um instante passado,
    o que é usado na validação por amostragem (Seção 4.12 do TCC I).
    """
    if await CityRepository(session).get(city_id) is None:
        raise NotFoundError("cidade não encontrada")

    until = as_of or datetime.now(timezone.utc)
    if until.tzinfo is None:
        until = until.replace(tzinfo=timezone.utc)
    since = until - timedelta(minutes=params.window_minutes)

    regions = await RegionRepository(session).list_with_geojson(city_id=city_id, with_geometry=with_geometry)
    vote_rows = await ParkingRecordRepository(session).latest_votes(since=since, until=until, city_id=city_id)
    votes: dict[int, list[coldstart.Vote]] = defaultdict(list)
    for rid, voter, found, recorded_at in vote_rows:
        votes[rid].append(coldstart.Vote(voter, found, recorded_at))

    cal = await load_city_calendar(session, city_id)
    local = until.astimezone(ZoneInfo(settings.TIMEZONE))
    day_type = cal.day_type(local.date())

    cascade = params.model == "cascade"
    history: dict[int, coldstart.HistoryCount] = {}
    if cascade:
        history = await _history(session, city_id, until, params, cal)
    alerts = await ReportRepository(session).active_counts_by_region(city_id, now=until)

    # Bairro de cada região: o polo aponta para o bairro (parent_id); o bairro é a raiz.
    family: dict[int, list[int]] = defaultdict(list)
    root_of: dict[int, int] = {}
    for region, _ in regions:
        root = region.parent_id or region.id
        root_of[region.id] = root
        family[root].append(region.id)

    cp = cascade_params()
    features = []
    for region, geometry in regions:
        if region_id is not None and region.id != region_id:
            continue
        members = family[root_of[region.id]]
        has_area = cascade and len(members) > 1
        area_votes = [v for m in members for v in votes.get(m, [])] if has_area else None
        area_hist = None
        if has_area:
            area_hist = coldstart.HistoryCount(
                sum(history[m].found for m in members if m in history),
                sum(history[m].total for m in members if m in history),
            )
        est = coldstart.estimate(
            zone_votes=votes.get(region.id, []),
            area_votes=area_votes,
            zone_history=history.get(region.id),
            area_history=area_hist,
            now=until,
            params=params,
            cascade=cp,
            alerts=alerts.get(region.id),
        )
        if not cascade:
            # Modelo do TCC I puro: a proporção simples da janela, sem peso nem cascata.
            est.level, est.index = est.baseline_level, est.baseline_index
            est.source = "none" if est.level == AvailabilityLevel.INSUFFICIENT else "live_zone"
            est.confidence = "none" if est.source == "none" else "medium"
            est.adjusted_by_reports = False
        features.append(
            AvailabilityFeature(
                geometry=geometry,
                properties=AvailabilityProperties(
                    region_id=region.id,
                    region_name=region.name,
                    level=est.level,
                    availability_index=est.index,
                    found_count=est.found_count,
                    not_found_count=est.not_found_count,
                    total=est.total,
                    source=est.source,
                    confidence=est.confidence,
                    effective_total=est.effective_total,
                    history_total=est.history_total,
                    baseline_level=est.baseline_level,
                    baseline_index=est.baseline_index,
                    adjusted_by_reports=est.adjusted_by_reports,
                    alerts=est.alerts,
                ),
            )
        )

    return AvailabilityCollection(
        city_id=city_id,
        evaluated_at=until,
        window_minutes=params.window_minutes,
        min_contributions=params.min_contributions,
        high_threshold=params.high_threshold,
        medium_threshold=params.medium_threshold,
        model=params.model,
        day_type=day_type,
        day_type_label=DAY_TYPE_LABELS[day_type],
        holiday_name=cal.holiday_name(local.date()),
        local_hour=local.hour,
        features=features,
    )


async def city_statistics(session: AsyncSession, city_id: int) -> CityStatistics:
    cities = CityRepository(session)
    if await cities.get(city_id) is None:
        raise NotFoundError("cidade não encontrada")
    records = ParkingRecordRepository(session)
    stored = await cities.get_statistics(city_id)
    last_24h, contributors = await records.city_summary(
        city_id=city_id, since_24h=datetime.now(timezone.utc) - timedelta(hours=24)
    )
    per_region = await records.count_per_region(city_id=city_id)
    return CityStatistics(
        city_id=city_id,
        total_records=stored.total_records if stored else 0,
        last_update=stored.last_update if stored else None,
        records_last_24h=last_24h,
        contributors=contributors,
        per_region=[RegionRecordCount(region_id=i, region_name=n, total_records=t) for i, n, t in per_region],
    )
