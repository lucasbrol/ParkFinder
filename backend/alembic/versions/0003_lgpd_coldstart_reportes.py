"""LGPD, favoritos, mitigação do cold start e reportes de eventos.

- users: versão e data do aceite da Política de Privacidade.
- saved_places: favoritos (Casa, Trabalho...).
- regions: tipo (bairro/polo) e bairro de origem do polo.
- parking_records: clima registrado e marca de anonimização.
- trips: origem da chance mostrada e o que a linha de base teria mostrado.
- predictions: índice, origem e viagem da estimativa.
- special_days: feriados municipais e férias escolares.
- reports e report_votes: "Reportar algo".

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-01
"""
from collections.abc import Sequence

import sqlalchemy as sa
from geoalchemy2 import Geometry

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.add_column("users", sa.Column("privacy_policy_version", sa.String(20), nullable=True))
    op.add_column("users", sa.Column("privacy_accepted_at", TZ, nullable=True))

    op.create_table(
        "saved_places",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(10), nullable=False, server_default="other"),
        sa.Column("name", sa.String(60), nullable=False),
        sa.Column("label", sa.String(255), nullable=True),
        sa.Column("location", Geometry("POINT", srid=4326, spatial_index=False), nullable=False),
        sa.Column("created_at", TZ, nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("kind IN ('home', 'work', 'other')", name="ck_saved_places_kind"),
    )
    op.create_index("ix_saved_places_user_id", "saved_places", ["user_id"])

    op.add_column("regions", sa.Column("kind", sa.String(20), nullable=True))
    op.add_column(
        "regions",
        sa.Column("parent_id", sa.Integer(), sa.ForeignKey("regions.id", ondelete="SET NULL"), nullable=True),
    )
    op.create_index("ix_regions_parent_id", "regions", ["parent_id"])

    op.add_column("parking_records", sa.Column("weather_code", sa.Integer(), nullable=True))
    op.add_column("parking_records", sa.Column("temperature_c", sa.Float(), nullable=True))
    op.add_column("parking_records", sa.Column("precipitation_mm", sa.Float(), nullable=True))
    op.add_column("parking_records", sa.Column("anonymized_at", TZ, nullable=True))

    op.add_column("trips", sa.Column("shown_source", sa.String(20), nullable=True))
    op.add_column("trips", sa.Column("baseline_level", sa.String(20), nullable=True))
    op.add_column("trips", sa.Column("baseline_index", sa.Float(), nullable=True))
    op.add_column("trips", sa.Column("anonymized_at", TZ, nullable=True))

    op.add_column("predictions", sa.Column("availability_index", sa.Float(), nullable=True))
    op.add_column("predictions", sa.Column("source", sa.String(20), nullable=True))
    op.add_column(
        "predictions",
        sa.Column("trip_id", sa.Integer(), sa.ForeignKey("trips.id", ondelete="SET NULL"), nullable=True),
    )
    op.create_index("ix_predictions_trip_id", "predictions", ["trip_id"])

    op.create_table(
        "special_days",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("city_id", sa.Integer(), sa.ForeignKey("cities.id", ondelete="CASCADE"), nullable=True),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.CheckConstraint("kind IN ('holiday', 'school_vacation')", name="ck_special_days_kind"),
        sa.CheckConstraint("end_date >= start_date", name="ck_special_days_range"),
    )
    op.create_index("ix_special_days_city_id", "special_days", ["city_id"])

    op.create_table(
        "reports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("city_id", sa.Integer(), sa.ForeignKey("cities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("region_id", sa.Integer(), sa.ForeignKey("regions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("note", sa.String(140), nullable=True),
        sa.Column("location", Geometry("POINT", srid=4326, spatial_index=False), nullable=False),
        sa.Column("confirmations", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("denials", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", TZ, nullable=False, server_default=sa.func.now()),
        sa.Column("expires_at", TZ, nullable=False),
        sa.Column("anonymized_at", TZ, nullable=True),
        sa.CheckConstraint(
            "kind IN ('road_closed', 'event', 'enforcement', 'lot_closed', 'other')", name="ck_reports_kind"
        ),
    )
    for col in ("city_id", "region_id", "user_id", "created_at", "expires_at"):
        op.create_index(f"ix_reports_{col}", "reports", [col])
    op.create_index("ix_reports_location", "reports", ["location"], postgresql_using="gist")

    op.create_table(
        "report_votes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("report_id", sa.Integer(), sa.ForeignKey("reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("still_there", sa.Boolean(), nullable=False),
        sa.Column("created_at", TZ, nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("report_id", "user_id", name="uq_report_votes_report_user"),
    )
    op.create_index("ix_report_votes_report_id", "report_votes", ["report_id"])


def downgrade() -> None:
    op.drop_table("report_votes")
    op.drop_table("reports")
    op.drop_table("special_days")
    op.drop_index("ix_predictions_trip_id", "predictions")
    for col in ("trip_id", "source", "availability_index"):
        op.drop_column("predictions", col)
    for col in ("anonymized_at", "baseline_index", "baseline_level", "shown_source"):
        op.drop_column("trips", col)
    for col in ("anonymized_at", "precipitation_mm", "temperature_c", "weather_code"):
        op.drop_column("parking_records", col)
    op.drop_index("ix_regions_parent_id", "regions")
    op.drop_column("regions", "parent_id")
    op.drop_column("regions", "kind")
    op.drop_table("saved_places")
    op.drop_column("users", "privacy_accepted_at")
    op.drop_column("users", "privacy_policy_version")
