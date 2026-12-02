"""Aplica a política de retenção (LGPD) uma vez.

A API já faz isso sozinha uma vez por dia (RETENTION_JOB_ENABLED). Este comando
serve para rodar na hora, por exemplo depois de mudar RETENTION_DAYS:

    docker compose exec backend python -m app.cli.apply_retention
"""
import asyncio

from app.core.config import settings
from app.db.session import SessionLocal, engine
from app.services.privacy_service import apply_retention


async def run() -> None:
    async with SessionLocal() as session:
        counts = await apply_retention(session)
    await engine.dispose()
    print(f"Retenção de {settings.RETENTION_DAYS} dias aplicada: {counts}")


if __name__ == "__main__":
    asyncio.run(run())
