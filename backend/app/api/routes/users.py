"""Usuários: perfil próprio e gestão pelo administrador ("Gerenciar Usuários")."""
from fastapi import APIRouter, Query

from app.api.deps import AdminUser, CurrentUser, SessionDep
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserAdminUpdate, UserOut
from app.services.errors import NotFoundError
from app.services.progress_service import Progress, user_progress

router = APIRouter(prefix="/users", tags=["usuários"])


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser):
    return user


@router.get("/me/progress", response_model=Progress)
async def my_progress(user: CurrentUser, session: SessionDep):
    """Pontos, nível, conquistas, sequência de dias e motoristas ajudados."""
    return await user_progress(session, user)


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
