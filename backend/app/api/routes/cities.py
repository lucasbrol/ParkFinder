"""Cidades, suas regiões, disponibilidade e estatísticas."""
from datetime import datetime

from fastapi import APIRouter, Query, Response, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import AdminUser, ClassificationParamsDep, SessionDep
from app.repositories.city_repository import CityRepository
from app.repositories.region_repository import RegionRepository
from app.schemas.availability import AvailabilityCollection, CityStatistics
from app.schemas.city import CityCreate, CityOut, CityUpdate
from app.schemas.region import RegionCollection, RegionCreate, RegionFeature, RegionOut, RegionProperties
from app.services import availability_service, evaluation_service
from app.services.errors import ConflictError, NotFoundError

router = APIRouter(prefix="/cities", tags=["cidades"])


async def _get_city_or_404(session, city_id: int):
    city = await CityRepository(session).get(city_id)
    if city is None:
        raise NotFoundError("cidade não encontrada")
    return city


@router.get("", response_model=list[CityOut])
async def list_cities(session: SessionDep):
    return await CityRepository(session).list_all()


@router.get("/{city_id}", response_model=CityOut)
async def get_city(city_id: int, session: SessionDep):
    return await _get_city_or_404(session, city_id)


@router.post("", response_model=CityOut, status_code=status.HTTP_201_CREATED)
async def create_city(data: CityCreate, _: AdminUser, session: SessionDep):
    try:
        city = await CityRepository(session).create(**data.model_dump())
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise ConflictError("cidade já cadastrada") from None
    return city


@router.patch("/{city_id}", response_model=CityOut)
async def update_city(city_id: int, data: CityUpdate, _: AdminUser, session: SessionDep):
    city = await _get_city_or_404(session, city_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(city, field, value.upper() if field == "state" else value)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise ConflictError("já existe uma cidade com esses dados") from None
    await session.refresh(city)
    return city


@router.delete("/{city_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_city(city_id: int, _: AdminUser, session: SessionDep):
    city = await _get_city_or_404(session, city_id)
    await CityRepository(session).delete(city)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{city_id}/regions", response_model=RegionCollection)
async def list_regions(city_id: int, session: SessionDep):
    """Regiões da cidade em GeoJSON, prontas para desenhar no mapa."""
    await _get_city_or_404(session, city_id)
    rows = await RegionRepository(session).list_with_geojson(city_id=city_id)
    return RegionCollection(
        features=[
            RegionFeature(geometry=geom, properties=RegionProperties.model_validate(region))
            for region, geom in rows
        ]
    )


@router.post("/{city_id}/regions", response_model=RegionOut, status_code=status.HTTP_201_CREATED)
async def create_region(city_id: int, data: RegionCreate, _: AdminUser, session: SessionDep):
    await _get_city_or_404(session, city_id)
    repo = RegionRepository(session)
    if data.parent_id is not None:
        parent = await repo.get(data.parent_id)
        if parent is None or parent.city_id != city_id:
            raise NotFoundError("bairro (parent_id) não encontrado nesta cidade")
    try:
        region = await repo.create(
            city_id=city_id, name=data.name, geometry=data.geometry, source=data.source,
            kind=data.kind, parent_id=data.parent_id,
        )
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise ConflictError("já existe uma região com esse nome nesta cidade") from None
    return region


@router.get("/{city_id}/availability", response_model=AvailabilityCollection)
async def city_availability(
    city_id: int,
    session: SessionDep,
    params: ClassificationParamsDep,
    as_of: datetime | None = Query(None, description="Avalia a janela que termina neste instante"),
    geometry: bool = Query(True, description="false = só os níveis, sem os polígonos (resposta muito menor)"),
):
    return await availability_service.city_availability(session, city_id, params, as_of, with_geometry=geometry)


@router.get("/{city_id}/statistics", response_model=CityStatistics)
async def city_statistics(city_id: int, _: AdminUser, session: SessionDep):
    return await availability_service.city_statistics(session, city_id)


@router.get("/{city_id}/prediction-evaluation", response_model=evaluation_service.PredictionEvaluation)
async def prediction_evaluation(
    city_id: int,
    _: AdminUser,
    session: SessionDep,
    since: datetime | None = None,
    until: datetime | None = None,
):
    """Compara a chance mostrada nas viagens com o feedback real (taxa de sucesso por classe e Brier)."""
    return await evaluation_service.evaluate(session, city_id, since, until)
