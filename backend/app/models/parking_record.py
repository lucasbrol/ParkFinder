"""Contribuição colaborativa (entidade ParkingRecord), núcleo do crowdsensing."""
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ParkingRecord(Base):
    __tablename__ = "parking_records"
    __table_args__ = (
        Index("ix_parking_records_location", "location", postgresql_using="gist"),
        # Acelera a contagem por região dentro da janela temporal.
        Index("ix_parking_records_region_recorded", "region_id", "recorded_at"),
        CheckConstraint("origin IN ('spontaneous', 'trip')", name="ck_parking_records_origin"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # SET NULL: se o usuário for removido (LGPD), o registro agregado é mantido anonimizado.
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    # Nulo quando o ponto não está contido em nenhuma região cadastrada.
    region_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id", ondelete="SET NULL"))
    # True = o usuário encontrou vaga; False = não encontrou.
    found_spot: Mapped[bool]
    location = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=False), nullable=False, deferred=True
    )
    # Precisão informada pelo GPS do aparelho, em metros (opcional).
    accuracy_m: Mapped[float | None]
    # "spontaneous" (botão "vagas aqui agora?") ou "trip" (feedback ao chegar ao destino).
    origin: Mapped[str] = mapped_column(String(20), default="spontaneous", server_default="spontaneous")
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    # Clima no momento do registro (Open-Meteo). Só registrado, ainda não entra no
    # cálculo: base para modelos preditivos futuros (Seção 4.13 do TCC I).
    weather_code: Mapped[int | None]
    temperature_c: Mapped[float | None]
    precipitation_mm: Mapped[float | None]
    # Retenção (LGPD): passado o prazo, a posição é arredondada (~100 m) e o vínculo
    # com o usuário é removido. Marca quando isso aconteceu.
    anonymized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
