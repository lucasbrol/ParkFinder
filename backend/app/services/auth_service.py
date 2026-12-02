"""Cadastro e autenticação de usuários."""
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate
from app.services.errors import AuthenticationError, ConflictError, ConsentRequiredError


async def register_user(
    session: AsyncSession, data: UserCreate, role: UserRole = UserRole.USER, *, require_consent: bool = True
) -> User:
    """Cadastra o usuário. O cadastro público exige o aceite da Política de Privacidade."""
    if require_consent and not data.accept_privacy:
        raise ConsentRequiredError("é preciso aceitar a Política de Privacidade para criar a conta")
    repo = UserRepository(session)
    if await repo.get_by_email(data.email):
        raise ConflictError("e-mail já cadastrado")
    user = await repo.create(
        name=data.name, email=data.email, password_hash=hash_password(data.password), role=role.value
    )
    if data.accept_privacy:
        user.privacy_policy_version = settings.PRIVACY_POLICY_VERSION
        user.privacy_accepted_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(user)
    return user


async def authenticate(session: AsyncSession, email: str, password: str) -> str:
    """Valida as credenciais e devolve um token JWT."""
    user = await UserRepository(session).get_by_email(email)
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        raise AuthenticationError("e-mail ou senha incorretos")
    return create_access_token(user.id, user.role)
