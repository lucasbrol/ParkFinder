"""Rotas REST das medições de vaga."""
from fastapi import APIRouter, Depends, Query
from geoalchemy2 import Geography
from geoalchemy2.shape import to_shape
from sqlalchemy import cast, func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.measurement import ParkingMeasurement
from app.schemas.measurement import MeasurementCreate, MeasurementOut

router = APIRouter(prefix="/measurements", tags=["measurements"])


def _to_out(m: ParkingMeasurement) -> MeasurementOut:
    """Converte o ponto geográfico do banco em latitude/longitude."""
    point = to_shape(m.location)
    return MeasurementOut(
        id=m.id,
        latitude=point.y,
        longitude=point.x,
        status=m.status,
        source=m.source,
        reported_at=m.reported_at,
    )


@router.post("", response_model=MeasurementOut, status_code=201)
def create_measurement(payload: MeasurementCreate, db: Session = Depends(get_db)):
    """Registra uma nova medição (envio colaborativo de um usuário)."""
    location = func.ST_SetSRID(
        func.ST_MakePoint(payload.longitude, payload.latitude), 4326
    )
    measurement = ParkingMeasurement(
        status=payload.status, source=payload.source, location=location
    )
    db.add(measurement)
    db.commit()
    db.refresh(measurement)
    return _to_out(measurement)


@router.get("", response_model=list[MeasurementOut])
def list_measurements(
    limit: int = Query(50, le=200), db: Session = Depends(get_db)
):
    """Lista as medições mais recentes."""
    stmt = (
        select(ParkingMeasurement)
        .order_by(ParkingMeasurement.reported_at.desc())
        .limit(limit)
    )
    return [_to_out(m) for m in db.scalars(stmt).all()]


@router.get("/nearby", response_model=list[MeasurementOut])
def nearby(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius_m: float = Query(500, gt=0, le=10000),
    db: Session = Depends(get_db),
):
    """Busca medições dentro de um raio (em metros) de um ponto.

    Demonstra o valor do PostGIS: ST_DWithin sobre o tipo geography
    calcula a distância real em metros sobre a superfície terrestre.
    """
    center = func.ST_SetSRID(func.ST_MakePoint(lon, lat), 4326)
    stmt = select(ParkingMeasurement).where(
        func.ST_DWithin(
            cast(ParkingMeasurement.location, Geography),
            cast(center, Geography),
            radius_m,
        )
    )
    return [_to_out(m) for m in db.scalars(stmt).all()]
