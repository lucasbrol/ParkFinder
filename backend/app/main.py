"""Ponto de entrada da API. Rode com: uvicorn app.main:app --reload"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import auth, cities, geocode, parking_lots, parking_records, regions, trips, users
from app.core.config import settings
from app.services.errors import DomainError

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="0.3.0",
    description=(
        "API do ParkFinder: auxílio ao estacionamento urbano baseado em crowdsensing "
        "e dados geoespaciais (TCC — Sistemas de Informação, UFV-CRP)."
    ),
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


for module in (auth, users, cities, regions, trips, parking_records, parking_lots, geocode):
    app.include_router(module.router, prefix=settings.API_V1_PREFIX)
