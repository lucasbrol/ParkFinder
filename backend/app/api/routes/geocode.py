"""Busca de endereços para o "para onde você vai?" (proxy para o Nominatim)."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.api.deps import CurrentUser, SessionDep
from app.repositories.city_repository import CityRepository
from app.services.errors import NotFoundError
from app.services.geocoding import NominatimClient, get_geocoder

router = APIRouter(prefix="/geocode", tags=["geocodificação"])

GeocoderDep = Annotated[NominatimClient, Depends(get_geocoder)]


class GeocodeResult(BaseModel):
    label: str
    full_label: str | None
    latitude: float
    longitude: float
    category: str | None
    type: str | None


@router.get("/search", response_model=list[GeocodeResult])
async def search(
    _: CurrentUser,
    session: SessionDep,
    geocoder: GeocoderDep,
    q: str = Query(..., min_length=3, max_length=200, description="Endereço ou nome do local"),
    city_id: int | None = Query(None, description="Restringe a busca aos arredores da cidade"),
    limit: int = Query(5, ge=1, le=10),
):
    """Busca executada quando o usuário confirma (não usar para autocompletar)."""
    near = None
    if city_id is not None:
        city = await CityRepository(session).get(city_id)
        if city is None:
            raise NotFoundError("cidade não encontrada")
        near = (city.latitude, city.longitude)
    return await geocoder.search(q, near=near, limit=limit)


@router.get("/reverse", response_model=GeocodeResult)
async def reverse(
    _: CurrentUser,
    geocoder: GeocoderDep,
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
):
    """Nome do local tocado no mapa."""
    result = await geocoder.reverse(latitude, longitude)
    if result is None:
        raise NotFoundError("nenhum endereço encontrado para este ponto")
    return result
