"""Feriados municipais e férias escolares (o histórico compara dias do mesmo tipo).

Os feriados nacionais são calculados automaticamente (app/services/calendar.py).
Esta tabela guarda o que depende da cidade e é preenchido pelo administrador.
"""
from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SpecialDay(Base):
    __tablename__ = "special_days"
    __table_args__ = (
        CheckConstraint("kind IN ('holiday', 'school_vacation')", name="ck_special_days_kind"),
        CheckConstraint("end_date >= start_date", name="ck_special_days_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # Nulo = vale para todas as cidades.
    city_id: Mapped[int | None] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(120))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
