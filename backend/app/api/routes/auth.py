"""Cadastro e login (casos de uso "Cadastrar-se", "Fazer Login" e "Autenticar")."""
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import SessionDep
from app.schemas.user import Token, UserCreate, UserOut
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["autenticação"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, session: SessionDep):
    return await auth_service.register_user(session, data)


@router.post("/login", response_model=Token)
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep):
    """Login padrão OAuth2 (form-urlencoded): `username` = e-mail, `password` = senha."""
    token = await auth_service.authenticate(session, form.username, form.password)
    return Token(access_token=token)
