"""Conexão assíncrona com o banco: engine, fábrica de sessões e dependência get_session."""
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """Fornece uma sessão por requisição (injetada via Depends nas rotas)."""
    async with SessionLocal() as session:
        yield session
