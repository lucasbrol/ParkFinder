"""Ponto de entrada da API. Rode com: uvicorn app.main:app --reload"""
from fastapi import FastAPI

from app.api import measurements
from app.core.config import settings

app = FastAPI(title=settings.PROJECT_NAME)


@app.get("/health", tags=["health"])
def health() -> dict:
    return {"status": "ok"}


app.include_router(measurements.router, prefix=settings.API_V1_PREFIX)
