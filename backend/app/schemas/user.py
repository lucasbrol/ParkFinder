"""Schemas de usuário e autenticação."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import BCRYPT_MAX_BYTES
from app.models.user import UserRole


class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8)
    # Consentimento explícito (LGPD, art. 8º). O cadastro público exige True.
    accept_privacy: bool = Field(False, description="Li e aceito a Política de Privacidade")

    @field_validator("name")
    @classmethod
    def _strip_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("nome muito curto")
        return v

    @field_validator("password")
    @classmethod
    def _bcrypt_limit(cls, v: str) -> str:
        if len(v.encode("utf-8")) > BCRYPT_MAX_BYTES:
            raise ValueError(f"a senha deve ter no máximo {BCRYPT_MAX_BYTES} bytes")
        return v


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime
    privacy_policy_version: str | None = None
    privacy_accepted_at: datetime | None = None


class UserAdminUpdate(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None


class ConsentIn(BaseModel):
    version: str = Field(..., max_length=20, description="Versão da política que o usuário leu e aceitou")


class PasswordConfirm(BaseModel):
    password: str = Field(..., min_length=1, max_length=200)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
