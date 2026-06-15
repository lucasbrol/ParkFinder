"""Configurações da aplicação, carregadas de variáveis de ambiente (.env)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PROJECT_NAME: str = "API de Auxílio ao Estacionamento"
    API_V1_PREFIX: str = "/api/v1"

    # Ex.: postgresql+psycopg2://usuario:senha@localhost:5432/vagas
    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/vagas"


settings = Settings()
