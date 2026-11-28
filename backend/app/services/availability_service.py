"""Cálculo da disponibilidade por região e das estatísticas da cidade."""
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.city_repository import CityRepository
from app.repositories.parking_record_repository import ParkingRecordRepository, VoteCount
from app.repositories.region_repository import RegionRepository
from app.schemas.availability import (
    AvailabilityCollection,
    AvailabilityFeature,
    AvailabilityProperties,
    CityStatistics,
    RegionRecordCount,
)
from app.services.classification import ClassificationParams, classify
from app.services.errors import NotFoundError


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

    regions = await RegionRepository(session).list_with_geojson(
        city_id=city_id, region_id=region_id, with_geometry=with_geometry
    )
    votes = await ParkingRecordRepository(session).count_votes(
        since=since, until=until, city_id=city_id, region_id=region_id
    )

    features = []
    for region, geometry in regions:
        count = votes.get(region.id, VoteCount(0, 0))
        result = classify(count.found_count, count.not_found_count, params)
        features.append(
            AvailabilityFeature(
                geometry=geometry,
                properties=AvailabilityProperties(
                    region_id=region.id,
                    region_name=region.name,
                    level=result.level,
                    availability_index=result.availability_index,
                    found_count=result.found_count,
                    not_found_count=result.not_found_count,
                    total=result.total,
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
