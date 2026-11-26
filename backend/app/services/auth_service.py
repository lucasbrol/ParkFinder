"""Cadastro e autenticação de usuários."""
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate
from app.services.errors import AuthenticationError, ConflictError


async def register_user(session: AsyncSession, data: UserCreate, role: UserRole = UserRole.USER) -> User:
    repo = UserRepository(session)
    if await repo.get_by_email(data.email):
        raise ConflictError("e-mail já cadastrado")
    user = await repo.create(
        name=data.name, email=data.email, password_hash=hash_password(data.password), role=role.value
    )
    await session.commit()
    return user


async def authenticate(session: AsyncSession, email: str, password: str) -> str:
    """Valida as credenciais e devolve um token JWT."""
    user = await UserRepository(session).get_by_email(email)
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        raise AuthenticationError("e-mail ou senha incorretos")
    return create_access_token(user.id, user.role)
