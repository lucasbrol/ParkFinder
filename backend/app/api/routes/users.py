"""Usuários: perfil, favoritos, destinos recentes, direitos LGPD e gestão pelo administrador."""
from typing import Any

from fastapi import APIRouter, Query, Response, status

from app.api.deps import AdminUser, CurrentUser, SessionDep
from app.repositories.saved_place_repository import SavedPlaceRepository
from app.repositories.user_repository import UserRepository
from app.schemas.place import RecentDestination, SavedPlaceCreate, SavedPlaceOut
from app.schemas.user import ConsentIn, PasswordConfirm, UserAdminUpdate, UserOut
from app.services import privacy_service
from app.services.errors import ConflictError, NotFoundError
from app.services.progress_service import Progress, user_progress

router = APIRouter(prefix="/users", tags=["usuários"])

MAX_SAVED_PLACES = 20


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser):
    return user


@router.get("/me/progress", response_model=Progress)
async def my_progress(user: CurrentUser, session: SessionDep):
    """Pontos, nível, conquistas, sequência de dias e motoristas ajudados."""
    return await user_progress(session, user)


# ---------- Favoritos e recentes ----------

@router.get("/me/places", response_model=list[SavedPlaceOut])
async def my_places(user: CurrentUser, session: SessionDep):
    return await SavedPlaceRepository(session).list_for_user(user.id)


@router.post("/me/places", response_model=SavedPlaceOut, status_code=status.HTTP_201_CREATED)
async def save_place(data: SavedPlaceCreate, user: CurrentUser, session: SessionDep):
    """Salva um favorito. Uma nova Casa (ou Trabalho) substitui a anterior."""
    name = data.resolved_name()
    if name is None:
        raise ConflictError("dê um nome ao favorito")
    repo = SavedPlaceRepository(session)
    if data.kind == "other" and await repo.count_for_user(user.id) >= MAX_SAVED_PLACES:
        raise ConflictError(f"limite de {MAX_SAVED_PLACES} favoritos atingido")
    place_id = await repo.create(
        user_id=user.id, kind=data.kind, name=name, label=data.label,
        latitude=data.latitude, longitude=data.longitude,
    )
    await session.commit()
    return await repo.get(place_id, user.id)


@router.delete("/me/places/{place_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_place(place_id: int, user: CurrentUser, session: SessionDep):
    if not await SavedPlaceRepository(session).delete(place_id, user.id):
        raise NotFoundError("favorito não encontrado")
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/recent-destinations", response_model=list[RecentDestination])
async def recent_destinations(user: CurrentUser, session: SessionDep, limit: int = Query(8, ge=1, le=20)):
    """Últimos destinos distintos, para escolher de novo com um toque (como no Waze)."""
    return await SavedPlaceRepository(session).recent_destinations(user.id, limit=limit)


@router.delete("/me/recent-destinations")
async def clear_history(user: CurrentUser, session: SessionDep) -> dict[str, int]:
    """Limpa o histórico: as viagens encerradas deixam de estar ligadas ao usuário."""
    return {"trips_anonymized": await privacy_service.clear_destination_history(session, user)}


# ---------- LGPD ----------

@router.post("/me/consent", response_model=UserOut)
async def give_consent(data: ConsentIn, user: CurrentUser, session: SessionDep):
    """Registra o aceite da versão atual da Política de Privacidade."""
    return await privacy_service.record_consent(session, user, data.version)


@router.get("/me/export")
async def export_my_data(user: CurrentUser, session: SessionDep) -> dict[str, Any]:
    """Todos os dados ligados à conta, em JSON (acesso e portabilidade, art. 18 da LGPD)."""
    return await privacy_service.export_data(session, user)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_account(data: PasswordConfirm, user: CurrentUser, session: SessionDep):
    """Exclui a conta (pede a senha). As contribuições ficam anônimas e arredondadas."""
    await privacy_service.delete_account(session, user, data.password)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- Administração ----------

@router.get("", response_model=list[UserOut])
async def list_users(
    _: AdminUser,
    session: SessionDep,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    return await UserRepository(session).list_all(offset=offset, limit=limit)


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(user_id: int, data: UserAdminUpdate, _: AdminUser, session: SessionDep):
    user = await UserRepository(session).get(user_id)
    if user is None:
        raise NotFoundError("usuário não encontrado")
    if data.role is not None:
        user.role = data.role.value
    if data.is_active is not None:
        user.is_active = data.is_active
    await session.commit()
    await session.refresh(user)
    return user
