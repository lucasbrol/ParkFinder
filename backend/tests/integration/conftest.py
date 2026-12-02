"""Infraestrutura dos testes de integração (exigem PostgreSQL + PostGIS).

Defina TEST_DATABASE_URL apontando para um banco DESCARTÁVEL. Ele é apagado e
recriado pelas migrações do Alembic no início da execução. Com o Docker Compose:

    TEST_DATABASE_URL=postgresql+asyncpg://parkfinder:parkfinder@localhost:5432/parkfinder_test
"""
import os
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from alembic import command
from alembic.config import Config
from app.core import security
from app.db.session import get_session
from app.main import app
from app.services import availability_service

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
BACKEND_DIR = Path(__file__).resolve().parents[2]

# Dois quadrados vizinhos em Ouro Branco (lon, lat), com ~1,1 km de lado.
CENTRO = {"type": "Polygon", "coordinates": [[[-43.700, -20.530], [-43.690, -20.530], [-43.690, -20.520], [-43.700, -20.520], [-43.700, -20.530]]]}
PIONEIROS = {"type": "Polygon", "coordinates": [[[-43.720, -20.515], [-43.705, -20.515], [-43.705, -20.505], [-43.720, -20.505], [-43.720, -20.515]]]}
PONTO_CENTRO = {"latitude": -20.525, "longitude": -43.695}
PONTO_PIONEIROS = {"latitude": -20.510, "longitude": -43.710}
PONTO_FORA = {"latitude": -20.600, "longitude": -43.600}


def pytest_collection_modifyitems(items):
    for item in items:
        if "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
            if not TEST_DATABASE_URL:
                item.add_marker(pytest.mark.skip(reason="defina TEST_DATABASE_URL para rodar"))


@pytest.fixture(scope="session")
def migrated_db():
    """Recria o esquema do zero usando as migrações reais (testa o Alembic também)."""
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.attributes["database_url"] = TEST_DATABASE_URL
    cfg.attributes["configure_logger"] = False
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    yield


@pytest_asyncio.fixture
async def engine(migrated_db):
    eng = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    async with eng.begin() as conn:
        await conn.execute(text(
            "TRUNCATE users, cities, regions, parking_records, predictions, statistics, trips, parking_lots, "
            "saved_places, special_days, reports, report_votes RESTART IDENTITY CASCADE"
        ))
    availability_service.clear_history_cache()  # os ids recomeçam do 1 a cada teste
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def client(engine, monkeypatch):
    monkeypatch.setattr(security.settings, "BCRYPT_ROUNDS", 4)
    monkeypatch.setattr(security.settings, "WEATHER_ENABLED", False)  # sem rede nos testes
    # Os testes da Seção 4.6 verificam a fórmula original; os da cascata pedem model=cascade.
    monkeypatch.setattr(security.settings, "AVAILABILITY_MODEL", "baseline")
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async def _session_override():
        async with maker() as session:
            yield session

    app.dependency_overrides[get_session] = _session_override
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def db(engine):
    """Conexão direta para preparar cenários (ex.: registros no passado).

    Sem transação externa: cada bloco de comandos termina com `await db.commit()`.
    """
    async with engine.connect() as conn:
        yield conn


async def make_user(client: AsyncClient, email: str, *, password: str = "senha-forte-123") -> dict:
    r = await client.post(
        "/api/v1/auth/register",
        json={"name": "Teste", "email": email, "password": password, "accept_privacy": True},
    )
    assert r.status_code == 201, r.text
    r = await client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


async def make_admin(client: AsyncClient, db, email: str = "admin@teste.com") -> dict:
    await make_user(client, email)
    await db.execute(text("UPDATE users SET role = 'admin' WHERE email = :e"), {"e": email})
    await db.commit()
    r = await client.post("/api/v1/auth/login", data={"username": email, "password": "senha-forte-123"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest_asyncio.fixture
async def admin(client, db) -> dict:
    return await make_admin(client, db)


@pytest_asyncio.fixture
async def city(client, admin) -> dict:
    """Cidade com duas regiões (Centro e Pioneiros)."""
    r = await client.post(
        "/api/v1/cities",
        json={"name": "Ouro Branco", "state": "mg", "latitude": -20.52, "longitude": -43.69},
        headers=admin,
    )
    assert r.status_code == 201, r.text
    c = r.json()
    for name, geom in (("Centro", CENTRO), ("Pioneiros", PIONEIROS)):
        r = await client.post(
            f"/api/v1/cities/{c['id']}/regions", json={"name": name, "geometry": geom, "source": "teste"}, headers=admin
        )
        assert r.status_code == 201, r.text
    return c
