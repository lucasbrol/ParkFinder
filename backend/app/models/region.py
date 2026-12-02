"""Região urbana de uma cidade, delimitada por polígono (entidade Region)."""
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Region(Base):
    __tablename__ = "regions"
    __table_args__ = (
        UniqueConstraint("city_id", "name", name="uq_regions_city_name"),
        # Índice espacial GiST (árvore R) usado pelo ST_Contains (Seção 2.5).
        Index("ix_regions_geometry", "geometry", postgresql_using="gist"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    # Procedência do polígono (ex.: "OSM + Voronoi"), útil para a rastreabilidade no TCC.
    source: Mapped[str | None] = mapped_column(String(255))
    # WGS84 (SRID 4326). Carregado sob demanda: as consultas pedem GeoJSON explicitamente.
    geometry = mapped_column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False), nullable=False, deferred=True
    )
    # "bairro" ou "polo". Um polo pertence a um bairro (parent_id): quando o polo tem
    # poucos dados, a estimativa usa o bairro inteiro (mitigação do cold start).
    kind: Mapped[str | None] = mapped_column(String(20))
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id", ondelete="SET NULL"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
