"""Reporte de evento temporário ("Reportar algo"), no estilo do Waze.

Expira sozinho e pode ser confirmado ou negado por quem passa perto.
"""
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

REPORT_KINDS = ("road_closed", "event", "enforcement", "lot_closed", "other")


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (
        Index("ix_reports_location", "location", postgresql_using="gist"),
        CheckConstraint(
            "kind IN ('road_closed', 'event', 'enforcement', 'lot_closed', 'other')", name="ck_reports_kind"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), index=True)
    region_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id", ondelete="SET NULL"), index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    note: Mapped[str | None] = mapped_column(String(140))
    location = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False, deferred=True)
    confirmations: Mapped[int] = mapped_column(default=0, server_default="0")
    denials: Mapped[int] = mapped_column(default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    anonymized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ReportVote(Base):
    """Resposta a "ainda está aí?". Um voto por usuário por reporte."""

    __tablename__ = "report_votes"
    __table_args__ = (UniqueConstraint("report_id", "user_id", name="uq_report_votes_report_user"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    still_there: Mapped[bool]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
