"""Estacionamentos: consulta pública e gestão pelo administrador."""
from fastapi import APIRouter, HTTPException, Query, Response, status

from app.api.deps import AdminUser, SessionDep
from app.repositories.city_repository import CityRepository
from app.repositories.parking_lot_repository import ParkingLotRepository
from app.schemas.parking_lot import ParkingLotCreate, ParkingLotOut, ParkingLotUpdate
from app.services.errors import NotFoundError

router = APIRouter(tags=["estacionamentos"])


@router.get("/cities/{city_id}/parking-lots", response_model=list[ParkingLotOut])
async def list_city_lots(city_id: int, session: SessionDep):
    if await CityRepository(session).get(city_id) is None:
        raise NotFoundError("cidade não encontrada")
    return await ParkingLotRepository(session).list_by_city(city_id)


@router.get("/parking-lots/nearby", response_model=list[ParkingLotOut])
async def nearby_lots(
    session: SessionDep,
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius_m: float = Query(800, gt=0, le=10_000),
    limit: int = Query(5, ge=1, le=50),
):
    """Estacionamentos mais próximos de um ponto (ex.: o destino escolhido)."""
    return await ParkingLotRepository(session).nearby(
        latitude=latitude, longitude=longitude, radius_m=radius_m, limit=limit
    )


@router.post("/cities/{city_id}/parking-lots", response_model=ParkingLotOut, status_code=status.HTTP_201_CREATED)
async def create_lot(city_id: int, data: ParkingLotCreate, _: AdminUser, session: SessionDep):
    if await CityRepository(session).get(city_id) is None:
        raise NotFoundError("cidade não encontrada")
    repo = ParkingLotRepository(session)
    lot_id = await repo.create(city_id=city_id, **data.model_dump())
    await session.commit()
    return await repo.get(lot_id)


@router.patch("/parking-lots/{lot_id}", response_model=ParkingLotOut)
async def update_lot(lot_id: int, data: ParkingLotUpdate, _: AdminUser, session: SessionDep):
    repo = ParkingLotRepository(session)
    if await repo.get(lot_id) is None:
        raise NotFoundError("estacionamento não encontrado")
    values = data.model_dump(exclude_unset=True)
    if ("latitude" in values) != ("longitude" in values):
        raise HTTPException(status_code=422, detail="informe latitude e longitude juntas")
    await repo.update(lot_id, **values)
    await session.commit()
    return await repo.get(lot_id)


@router.delete("/parking-lots/{lot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lot(lot_id: int, _: AdminUser, session: SessionDep):
    repo = ParkingLotRepository(session)
    if await repo.get(lot_id) is None:
        raise NotFoundError("estacionamento não encontrado")
    await repo.delete(lot_id)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
