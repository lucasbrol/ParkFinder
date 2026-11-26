"""Estacionamento (público ou pago) exibido no mapa como alternativa ao motorista."""
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ParkingLot(Base):
    __tablename__ = "parking_lots"
    __table_args__ = (Index("ix_parking_lots_location", "location", postgresql_using="gist"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), index=True)
    name: Mapped[str | None] = mapped_column(String(120))
    location = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False, deferred=True)
    # True = pago, False = gratuito, None = desconhecido.
    fee: Mapped[bool | None]
    price_info: Mapped[str | None] = mapped_column(String(120))
    capacity: Mapped[int | None]
    # Valores do OSM: public, customers, private...
    access: Mapped[str | None] = mapped_column(String(30))
    # Valores do OSM: surface, multi-storey, underground, street_side...
    kind: Mapped[str | None] = mapped_column(String(30))
    opening_hours: Mapped[str | None] = mapped_column(String(255))
    # "osm" ou "levantamento" (coleta de campo), para rastreabilidade no TCC.
    source: Mapped[str] = mapped_column(String(30), default="levantamento", server_default="levantamento")
    osm_id: Mapped[str | None] = mapped_column(String(30), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
