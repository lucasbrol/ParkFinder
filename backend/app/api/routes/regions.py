"""Operações sobre uma região específica."""
from datetime import datetime

from fastapi import APIRouter, Query, Response, status

from app.api.deps import AdminUser, ClassificationParamsDep, SessionDep
from app.repositories.region_repository import RegionRepository
from app.schemas.availability import AvailabilityFeature
from app.schemas.region import RegionOut
from app.services import availability_service
from app.services.errors import NotFoundError

router = APIRouter(prefix="/regions", tags=["regiões"])


@router.get("/locate", response_model=RegionOut)
async def locate_region(
    session: SessionDep,
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
):
    """Região que contém o ponto (ex.: posição atual do usuário). 404 se nenhuma."""
    region = await RegionRepository(session).find_containing(latitude=latitude, longitude=longitude)
    if region is None:
        raise NotFoundError("nenhuma região cadastrada contém este ponto")
    return region


@router.get("/{region_id}", response_model=RegionOut)
async def get_region(region_id: int, session: SessionDep):
    region = await RegionRepository(session).get(region_id)
    if region is None:
        raise NotFoundError("região não encontrada")
    return region


@router.delete("/{region_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_region(region_id: int, _: AdminUser, session: SessionDep):
    repo = RegionRepository(session)
    region = await repo.get(region_id)
    if region is None:
        raise NotFoundError("região não encontrada")
    await repo.delete(region)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{region_id}/availability", response_model=AvailabilityFeature)
async def region_availability(
    region_id: int,
    session: SessionDep,
    params: ClassificationParamsDep,
    as_of: datetime | None = Query(None, description="Avalia a janela que termina neste instante"),
):
    region = await RegionRepository(session).get(region_id)
    if region is None:
        raise NotFoundError("região não encontrada")
    collection = await availability_service.city_availability(
        session, region.city_id, params, as_of, region_id=region_id
    )
    return collection.features[0]
