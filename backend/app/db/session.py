"""Conexão com o banco: engine, fábrica de sessões e dependência get_db."""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db() -> Generator[Session, None, None]:
    """Fornece uma sessão por requisição (injetada via Depends nas rotas)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
