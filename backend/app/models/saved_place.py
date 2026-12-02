"""Lugar favorito do usuário (Casa, Trabalho ou outro), para escolher o destino com um toque."""
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SavedPlace(Base):
    __tablename__ = "saved_places"
    __table_args__ = (CheckConstraint("kind IN ('home', 'work', 'other')", name="ck_saved_places_kind"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # CASCADE: excluir a conta apaga os favoritos (dado pessoal sem uso agregado).
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(10), default="other")
    name: Mapped[str] = mapped_column(String(60))
    label: Mapped[str | None] = mapped_column(String(255))
    location = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False, deferred=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
