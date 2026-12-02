"""Fluxo orientado ao destino.

1. O motorista escolhe o destino -> a viagem guarda a chance mostrada naquele momento.
2. Ao chegar (opcional) -> registra a hora da chegada.
3. Feedback "conseguiu estacionar?" -> vira uma contribuição (origin="trip")
   datada na chegada e entra no índice da região do destino.
"""
import math
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.prediction import Prediction
from app.models.trip import TripStatus
from app.models.user import User
from app.repositories.city_repository import CityRepository
from app.repositories.parking_lot_repository import ParkingLotRepository
from app.repositories.parking_record_repository import ParkingRecordRepository
from app.repositories.region_repository import RegionRepository
from app.repositories.trip_repository import OPEN_STATUSES, TripRepository
from app.schemas.trip import TripArrival, TripCreate, TripFeedback, TripOut, TripStartOut
from app.services import availability_service, record_service
from app.services.classification import ClassificationParams
from app.services.errors import ConflictError, NotFoundError

# Confiança registrada na entidade Prediction (0 a 1).
CONFIDENCE_SCORE = {"high": 0.9, "medium": 0.6, "low": 0.3, "none": 0.0}


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distância de haversine em metros (suficiente para a escala de uma cidade)."""
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _deadline(started_at: datetime) -> datetime:
    return started_at + timedelta(hours=settings.TRIP_FEEDBACK_HOURS)


def to_out(row: dict[str, Any]) -> TripOut:
    fields = {k: v for k, v in row.items() if k in TripOut.model_fields}
    return TripOut(**fields, feedback_deadline=_deadline(row["started_at"]))


async def _get_or_404(session: AsyncSession, trip_id: int, user: User) -> dict[str, Any]:
    row = await TripRepository(session).get_for_user(trip_id, user.id)
    if row is None:
        raise NotFoundError("viagem não encontrada")
    return row


async def start_trip(session: AsyncSession, user: User, data: TripCreate) -> TripStartOut:
    trips = TripRepository(session)
    await trips.cancel_open(user.id)  # só uma viagem em andamento por usuário

    region = await RegionRepository(session).find_containing(latitude=data.latitude, longitude=data.longitude)
    availability = collection = None
    if region is not None:
        collection = await availability_service.city_availability(
            session, region.city_id, ClassificationParams.from_settings(), region_id=region.id
        )
        availability = collection.features[0]

    props = availability.properties if availability else None
    trip_id = await trips.create(
        user_id=user.id,
        latitude=data.latitude,
        longitude=data.longitude,
        label=data.label,
        region_id=region.id if region else None,
        shown_level=props.level.value if props else None,
        shown_index=props.availability_index if props else None,
        shown_total=props.total if props else None,
    )
    if props is not None:
        await trips.update(
            trip_id,
            shown_source=props.source,
            baseline_level=props.baseline_level.value if props.baseline_level else None,
            baseline_index=props.baseline_index,
        )
        # Entidade Prediction: o que foi estimado, de onde veio e por qual modelo.
        await session.execute(
            insert(Prediction).values(
                region_id=region.id,
                trip_id=trip_id,
                availability_level=props.level.value,
                availability_index=props.availability_index,
                source=props.source,
                confidence=CONFIDENCE_SCORE.get(props.confidence, 0.0),
                model_version=f"{collection.model}-v1",
            )
        )
    lots = await ParkingLotRepository(session).nearby(
        latitude=data.latitude,
        longitude=data.longitude,
        radius_m=settings.NEARBY_LOTS_RADIUS_M,
        limit=settings.NEARBY_LOTS_LIMIT,
    )
    await session.commit()

    row = await trips.get_for_user(trip_id, user.id)
    return TripStartOut(**to_out(row).model_dump(), availability=availability, nearby_parking_lots=lots)


async def arrive(session: AsyncSession, user: User, trip_id: int, data: TripArrival) -> TripOut:
    row = await _get_or_404(session, trip_id, user)
    if row["status"] == TripStatus.ACTIVE.value:
        await TripRepository(session).update(trip_id, status=TripStatus.ARRIVED.value, arrived_at=func.now())
        await session.commit()
        row = await _get_or_404(session, trip_id, user)
    elif row["status"] != TripStatus.ARRIVED.value:
        raise ConflictError(f"viagem já está '{row['status']}'")
    return to_out(row)


async def give_feedback(session: AsyncSession, user: User, trip_id: int, data: TripFeedback) -> TripOut:
    row = await _get_or_404(session, trip_id, user)
    if row["status"] == TripStatus.COMPLETED.value:
        raise ConflictError("o feedback desta viagem já foi enviado")
    if row["status"] not in OPEN_STATUSES:
        raise ConflictError(f"viagem já está '{row['status']}'")
    if datetime.now(timezone.utc) > _deadline(row["started_at"]):
        raise ConflictError("prazo para o feedback desta viagem expirou")

    # Onde: o GPS da resposta, se estiver perto do destino; senão, o próprio destino.
    dest_lat, dest_lon = row["destination_latitude"], row["destination_longitude"]
    lat, lon = dest_lat, dest_lon
    if data.latitude is not None and data.longitude is not None:
        if distance_m(data.latitude, data.longitude, dest_lat, dest_lon) <= settings.TRIP_FEEDBACK_MAX_DISTANCE_M:
            lat, lon = data.latitude, data.longitude

    region = await RegionRepository(session).find_containing(latitude=lat, longitude=lon)
    weather = await record_service.city_weather(session, region)
    # Quando: a chegada, se registrada; senão, agora (servidor).
    record_id, recorded_at = await ParkingRecordRepository(session).create(
        user_id=user.id,
        region_id=region.id if region else None,
        found_spot=data.found_spot,
        latitude=lat,
        longitude=lon,
        accuracy_m=data.accuracy_m,
        origin="trip",
        recorded_at=row["arrived_at"],
        weather=weather,
    )
    if region is not None:
        await CityRepository(session).increment_statistics(region.city_id, recorded_at)
    await TripRepository(session).update(
        trip_id,
        status=TripStatus.COMPLETED.value,
        feedback_at=func.now(),
        found_spot=data.found_spot,
        record_id=record_id,
    )
    await session.commit()
    return to_out(await _get_or_404(session, trip_id, user))


async def cancel(session: AsyncSession, user: User, trip_id: int) -> TripOut:
    row = await _get_or_404(session, trip_id, user)
    if row["status"] not in OPEN_STATUSES:
        raise ConflictError(f"viagem já está '{row['status']}'")
    await TripRepository(session).update(trip_id, status=TripStatus.CANCELLED.value)
    await session.commit()
    return to_out(await _get_or_404(session, trip_id, user))


async def current_trip(session: AsyncSession, user: User) -> TripOut | None:
    since = datetime.now(timezone.utc) - timedelta(hours=settings.TRIP_FEEDBACK_HOURS)
    row = await TripRepository(session).get_open_for_user(user.id, started_after=since)
    return to_out(row) if row else None
