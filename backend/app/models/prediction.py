"""Resultado de modelo preditivo (entidade Prediction).

Reservada para trabalhos futuros (Seção 4.13): ainda não é preenchida pelo sistema.
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id", ondelete="CASCADE"), index=True)
    availability_level: Mapped[str] = mapped_column(String(20))
    confidence: Mapped[float]
    model_version: Mapped[str | None] = mapped_column(String(60))
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
