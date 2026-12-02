"""Viagem: o motorista informa o destino, vê a chance e depois dá o feedback."""
import enum
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TripStatus(str, enum.Enum):
    ACTIVE = "active"          # a caminho
    ARRIVED = "arrived"        # chegou, aguardando o feedback
    COMPLETED = "completed"    # feedback recebido
    CANCELLED = "cancelled"    # desistiu ou iniciou outra viagem


class Trip(Base):
    __tablename__ = "trips"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'arrived', 'completed', 'cancelled')", name="ck_trips_status"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    region_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id", ondelete="SET NULL"), index=True)
    destination = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False, deferred=True)
    destination_label: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(20), default=TripStatus.ACTIVE.value, server_default="active")

    # Chance exibida ao motorista no início da viagem (base para avaliar as previsões).
    shown_level: Mapped[str | None] = mapped_column(String(20))
    shown_index: Mapped[float | None]
    shown_total: Mapped[int | None]
    # De onde veio a chance mostrada (live_zone, live_area, history, none) e o que o
    # modelo original do TCC I (linha de base) teria mostrado, para comparar os dois.
    shown_source: Mapped[str | None] = mapped_column(String(20))
    baseline_level: Mapped[str | None] = mapped_column(String(20))
    baseline_index: Mapped[float | None]

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    arrived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    feedback_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    found_spot: Mapped[bool | None]
    record_id: Mapped[int | None] = mapped_column(ForeignKey("parking_records.id", ondelete="SET NULL"))
    anonymized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
