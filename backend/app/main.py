"""Ponto de entrada da API. Rode com: uvicorn app.main:app --reload"""
import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    auth,
    calendar,
    cities,
    geocode,
    legal,
    parking_lots,
    parking_records,
    regions,
    reports,
    trips,
    users,
)
from app.core.config import settings
from app.services.errors import DomainError

logger = logging.getLogger("parkfinder")


async def _retention_loop() -> None:
    """Aplica a retenção da LGPD ao subir e depois uma vez por dia."""
    from app.db.session import SessionLocal
    from app.services.privacy_service import apply_retention

    while True:
        try:
            async with SessionLocal() as session:
                counts = await apply_retention(session)
            logger.info("retenção LGPD aplicada: %s", counts)
        except Exception:  # o banco pode ainda não estar pronto; tenta de novo amanhã
            logger.exception("falha ao aplicar a retenção LGPD")
        await asyncio.sleep(24 * 60 * 60)


@contextlib.asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    task = asyncio.create_task(_retention_loop()) if settings.RETENTION_JOB_ENABLED else None
    yield
    if task is not None:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="0.4.0",
    description=(
        "API do ParkFinder: auxílio ao estacionamento urbano baseado em crowdsensing "
        "e dados geoespaciais (TCC — Sistemas de Informação, UFV-CRP)."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(DomainError)
async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
    headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=headers)


@app.get("/health", tags=["saúde"])
async def health() -> dict:
    return {"status": "ok"}


for module in (auth, users, legal, cities, regions, trips, parking_records, parking_lots, geocode, reports, calendar):
    app.include_router(module.router, prefix=settings.API_V1_PREFIX)
