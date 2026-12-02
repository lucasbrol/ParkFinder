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

    # Fluxo de viagem (destino -> chance -> feedback).
    TRIP_FEEDBACK_HOURS: int = 3
    TRIP_FEEDBACK_MAX_DISTANCE_M: float = 500.0
    NEARBY_LOTS_RADIUS_M: float = 800.0
    NEARBY_LOTS_LIMIT: int = 5

    # Fuso usado em métricas por dia (sequência de dias, "ajudados hoje").
    TIMEZONE: str = "America/Sao_Paulo"

    # Geocodificação (proxy para o Nominatim). A política de uso exige identificar
    # a aplicação: defina NOMINATIM_USER_AGENT com um contato (ex.: seu e-mail).
    NOMINATIM_URL: str = "https://nominatim.openstreetmap.org"
    NOMINATIM_USER_AGENT: str = "ParkFinder-TCC/0.3"
    GEOCODE_CACHE_SIZE: int = 500

    # Mitigação do cold start (docs/FONTES.md, seção 3.5). "baseline" = só o modelo
    # do TCC I; "cascade" = zona -> bairro -> histórico, com peso pelo tempo.
    AVAILABILITY_MODEL: str = "cascade"
    DECAY_HALF_LIFE_MINUTES: float = 30.0
    HISTORY_WEEKS: int = 8
    HISTORY_HOUR_SPAN: int = 1
    HISTORY_MIN_CONTRIBUTIONS: int = 8
    PRIOR_STRENGTH: float = 2.0
    HISTORY_CACHE_SECONDS: int = 600
    # Reporte de evento ou feira na região: reduz a chance (hipótese a medir pelo Brier).
    REPORT_EVENT_FACTOR: float = 0.8

    # Clima (Open-Meteo, sem chave): só registrado em cada contribuição.
    WEATHER_ENABLED: bool = True
    OPEN_METEO_URL: str = "https://api.open-meteo.com/v1/forecast"
    WEATHER_CACHE_MINUTES: int = 15

    # LGPD (Lei 13.709/2018).
    PRIVACY_POLICY_VERSION: str = "2026-12-01"
    PRIVACY_CONTACT: str = "o responsável pelo projeto ParkFinder (UFV – Campus Rio Paranaíba)"
    RETENTION_DAYS: int = 90
    # Grade do arredondamento após o prazo: 0,001° ~ 110 m.
    RETENTION_GRID_DEGREES: float = 0.001
    RETENTION_JOB_ENABLED: bool = True

    CORS_ORIGINS: list[str] = ["*"]


settings = Settings()
