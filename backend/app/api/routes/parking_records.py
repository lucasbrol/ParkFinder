"""Contribuições colaborativas ("Registrar Ocorrência de Vaga", "Consultar Histórico",
"Visualizar Registros")."""
from datetime import datetime

from fastapi import APIRouter, Query, status

from app.api.deps import AdminUser, CurrentUser, SessionDep
from app.repositories.parking_record_repository import ParkingRecordRepository
from app.schemas.parking_record import ParkingRecordAdminOut, ParkingRecordCreate, ParkingRecordOut
from app.services import record_service

router = APIRouter(prefix="/parking-records", tags=["contribuições"])


@router.post("", response_model=ParkingRecordOut, status_code=status.HTTP_201_CREATED)
async def create_record(data: ParkingRecordCreate, user: CurrentUser, session: SessionDep):
    """Registra se o usuário encontrou ou não vaga na posição informada.

    A região é atribuída automaticamente por operação espacial. Se o ponto
    estiver fora de todas as regiões, o registro é guardado com `region_id` nulo.
    """
    return await record_service.create_record(session, user, data)


@router.get("/me", response_model=list[ParkingRecordOut])
async def my_records(
    user: CurrentUser,
    session: SessionDep,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    return await ParkingRecordRepository(session).search(user_id=user.id, offset=offset, limit=limit)


@router.get("", response_model=list[ParkingRecordAdminOut])
async def list_records(
    _: AdminUser,
    session: SessionDep,
    city_id: int | None = None,
    region_id: int | None = None,
    since: datetime | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
):
    return await ParkingRecordRepository(session).search(
        city_id=city_id, region_id=region_id, since=since, offset=offset, limit=limit
    )
