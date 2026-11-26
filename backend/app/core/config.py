"""Configurações da aplicação, carregadas de variáveis de ambiente (.env)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PROJECT_NAME: str = "ParkFinder API"
    API_V1_PREFIX: str = "/api/v1"

    # Ex.: postgresql+asyncpg://usuario:senha@localhost:5432/parkfinder
    DATABASE_URL: str = "postgresql+asyncpg://parkfinder:parkfinder@localhost:5432/parkfinder"

    # Segurança (Seção 4.10 do TCC I): JWT + bcrypt.
    JWT_SECRET_KEY: str = "dev-somente-troque-esta-chave-em-producao"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    BCRYPT_ROUNDS: int = 12

    # Modelo de classificação (Seção 4.6 do TCC I). Valores iniciais,
    # configuráveis para a calibração empírica prevista na Seção 4.12.
    AVAILABILITY_WINDOW_MINUTES: int = 60
    AVAILABILITY_MIN_CONTRIBUTIONS: int = 5
    AVAILABILITY_HIGH_THRESHOLD: float = 0.70
    AVAILABILITY_MEDIUM_THRESHOLD: float = 0.40

    CORS_ORIGINS: list[str] = ["*"]


settings = Settings()
