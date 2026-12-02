"""Estimativa de disponibilidade mostrada a um motorista (entidade Prediction).

Gravada quando uma viagem começa: guarda o que o modelo estimou, de onde veio a
estimativa e qual versão do modelo a produziu. Depois é comparada ao feedback da viagem.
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
    availability_index: Mapped[float | None]
    source: Mapped[str | None] = mapped_column(String(20))
    trip_id: Mapped[int | None] = mapped_column(ForeignKey("trips.id", ondelete="SET NULL"), index=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
