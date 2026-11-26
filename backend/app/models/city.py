"""Cidade atendida (entidade City). Base do suporte multicidade."""
from datetime import datetime

from sqlalchemy import DateTime, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class City(Base):
    __tablename__ = "cities"
    __table_args__ = (
        UniqueConstraint("name", "state", "country", name="uq_cities_name_state_country"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    state: Mapped[str] = mapped_column(String(2))
    country: Mapped[str] = mapped_column(String(60), default="Brasil", server_default="Brasil")
    # Centro de referência da cidade (posição inicial do mapa no app).
    latitude: Mapped[float]
    longitude: Mapped[float]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
