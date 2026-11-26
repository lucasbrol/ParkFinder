"""Viagens: "para onde você vai?" -> chance no destino -> feedback ao chegar."""
from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, SessionDep
from app.repositories.trip_repository import TripRepository
from app.schemas.trip import TripArrival, TripCreate, TripFeedback, TripOut, TripStartOut
from app.services import trip_service

router = APIRouter(prefix="/trips", tags=["viagens"])


@router.post("", response_model=TripStartOut, status_code=status.HTTP_201_CREATED)
async def start_trip(data: TripCreate, user: CurrentUser, session: SessionDep):
    """Inicia uma viagem até o destino e devolve a chance de estacionar lá.

    Também lista os estacionamentos próximos ao destino. Uma viagem em
    andamento do mesmo usuário é cancelada automaticamente.
    """
    return await trip_service.start_trip(session, user, data)


@router.get("/current", response_model=TripOut | None)
async def current_trip(user: CurrentUser, session: SessionDep):
    """Viagem em andamento (a caminho ou aguardando feedback), ou `null`."""
    return await trip_service.current_trip(session, user)


@router.get("/me", response_model=list[TripOut])
async def my_trips(
    user: CurrentUser,
    session: SessionDep,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    rows = await TripRepository(session).list_for_user(user.id, offset=offset, limit=limit)
    return [trip_service.to_out(r) for r in rows]


@router.post("/{trip_id}/arrive", response_model=TripOut)
async def arrive(trip_id: int, user: CurrentUser, session: SessionDep, data: TripArrival | None = None):
    """Registra a chegada ao destino (toque em "Cheguei" ou detecção pelo GPS)."""
    return await trip_service.arrive(session, user, trip_id, data or TripArrival())


@router.post("/{trip_id}/feedback", response_model=TripOut)
async def feedback(trip_id: int, data: TripFeedback, user: CurrentUser, session: SessionDep):
    """"Conseguiu estacionar?" A resposta vira uma contribuição para a região do destino."""
    return await trip_service.give_feedback(session, user, trip_id, data)


@router.post("/{trip_id}/cancel", response_model=TripOut)
async def cancel(trip_id: int, user: CurrentUser, session: SessionDep):
    return await trip_service.cancel(session, user, trip_id)
