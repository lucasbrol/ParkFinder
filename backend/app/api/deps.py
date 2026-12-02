"""Dependências compartilhadas pelas rotas: sessão de banco e usuário autenticado."""
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import decode_access_token
from app.db.session import get_session
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.services.classification import ClassificationParams

SessionDep = Annotated[AsyncSession, Depends(get_session)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/auth/login")

_credentials_error = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="credenciais inválidas ou expiradas",
    headers={"WWW-Authenticate": "Bearer"},
)


async def get_current_user(session: SessionDep, token: Annotated[str, Depends(oauth2_scheme)]) -> User:
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise _credentials_error from None
    user = await UserRepository(session).get(user_id)
    if user is None or not user.is_active:
        raise _credentials_error
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def require_admin(user: CurrentUser) -> User:
    if user.role != UserRole.ADMIN.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="acesso restrito a administradores")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


def classification_params(
    window_minutes: int | None = Query(None, ge=1, le=24 * 60, description="Sobrescreve a janela, em minutos (calibração)"),
    min_contributions: int | None = Query(None, ge=1, le=1000, description="Sobrescreve o mínimo de contribuições (calibração)"),
    high_threshold: float | None = Query(None, ge=0, le=1, description="Sobrescreve o limiar de alta disponibilidade"),
    medium_threshold: float | None = Query(None, ge=0, le=1, description="Sobrescreve o limiar de média disponibilidade"),
    model: str | None = Query(
        None, pattern="^(baseline|cascade)$",
        description="baseline = modelo do TCC I; cascade = com mitigação do cold start (padrão do .env)",
    ),
) -> ClassificationParams:
    """Parâmetros do modelo de classificação (Seção 4.6). Sem sobrescrita, usa os do .env."""
    try:
        return ClassificationParams.from_settings(
            window_minutes=window_minutes,
            min_contributions=min_contributions,
            high_threshold=high_threshold,
            medium_threshold=medium_threshold,
            model=model,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


ClassificationParamsDep = Annotated[ClassificationParams, Depends(classification_params)]
