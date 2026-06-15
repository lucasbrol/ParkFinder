"""Modelo de uma medição de vaga.

Cada registro representa uma observação sobre o estado de uma vaga em um
ponto geográfico — vinda do usuário (crowdsensing) ou de imagem de satélite.
"""
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ParkingMeasurement(Base):
    __tablename__ = "parking_measurements"

    id: Mapped[int] = mapped_column(primary_key=True)

    # 'free' (livre) ou 'occupied' (ocupada)
    status: Mapped[str] = mapped_column(String(20), nullable=False)

    # 'crowdsensing' ou 'satellite'
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="crowdsensing")

    # Ponto geográfico em WGS84 (SRID 4326): longitude/latitude.
    location = mapped_column(
        Geometry(geometry_type="POINT", srid=4326), nullable=False
    )

    reported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
