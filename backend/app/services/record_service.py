"""Registro de contribuições (fluxo do diagrama de sequência, Figura 8 do TCC I)."""
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.city_repository import CityRepository
from app.repositories.parking_record_repository import ParkingRecordRepository
from app.repositories.region_repository import RegionRepository
from app.schemas.parking_record import ParkingRecordCreate, ParkingRecordOut


async def create_record(session: AsyncSession, user: User, data: ParkingRecordCreate) -> ParkingRecordOut:
    # 1. Associação espacial: em qual região o ponto está (ST_Contains).
    region = await RegionRepository(session).find_containing(
        latitude=data.latitude, longitude=data.longitude
    )
    # 2. Persistência da contribuição com data/hora do servidor.
    record_id, recorded_at = await ParkingRecordRepository(session).create(
        user_id=user.id,
        region_id=region.id if region else None,
        found_spot=data.found_spot,
        latitude=data.latitude,
        longitude=data.longitude,
        accuracy_m=data.accuracy_m,
    )
    # 3. Atualização das estatísticas agregadas da cidade.
    if region is not None:
        await CityRepository(session).increment_statistics(region.city_id, recorded_at)
    await session.commit()

    return ParkingRecordOut(
        id=record_id,
        latitude=data.latitude,
        longitude=data.longitude,
        found_spot=data.found_spot,
        accuracy_m=data.accuracy_m,
        recorded_at=recorded_at,
        region_id=region.id if region else None,
        region_name=region.name if region else None,
        city_id=region.city_id if region else None,
    )
