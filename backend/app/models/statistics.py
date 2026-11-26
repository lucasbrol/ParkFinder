"""Métricas agregadas por cidade (entidade Statistics)."""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Statistics(Base):
    __tablename__ = "statistics"

    id: Mapped[int] = mapped_column(primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), unique=True)
    total_records: Mapped[int] = mapped_column(default=0, server_default="0")
    last_update: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
