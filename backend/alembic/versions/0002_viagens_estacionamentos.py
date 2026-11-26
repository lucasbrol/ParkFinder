"""Viagens (fluxo orientado ao destino), estacionamentos e origem das contribuições.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-26
"""
from collections.abc import Sequence

import sqlalchemy as sa
from geoalchemy2 import Geometry

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "parking_records",
        sa.Column("origin", sa.String(20), nullable=False, server_default="spontaneous"),
    )
    op.create_check_constraint(
        "ck_parking_records_origin", "parking_records", "origin IN ('spontaneous', 'trip')"
    )

    op.create_table(
        "parking_lots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("city_id", sa.Integer(), sa.ForeignKey("cities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(120), nullable=True),
        sa.Column("location", Geometry("POINT", srid=4326, spatial_index=False), nullable=False),
        sa.Column("fee", sa.Boolean(), nullable=True),
        sa.Column("price_info", sa.String(120), nullable=True),
        sa.Column("capacity", sa.Integer(), nullable=True),
        sa.Column("access", sa.String(30), nullable=True),
        sa.Column("kind", sa.String(30), nullable=True),
        sa.Column("opening_hours", sa.String(255), nullable=True),
        sa.Column("source", sa.String(30), nullable=False, server_default="levantamento"),
        sa.Column("osm_id", sa.String(30), nullable=True, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_parking_lots_city_id", "parking_lots", ["city_id"])
    op.create_index("ix_parking_lots_location", "parking_lots", ["location"], postgresql_using="gist")

    op.create_table(
        "trips",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("region_id", sa.Integer(), sa.ForeignKey("regions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("destination", Geometry("POINT", srid=4326, spatial_index=False), nullable=False),
        sa.Column("destination_label", sa.String(255), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("shown_level", sa.String(20), nullable=True),
        sa.Column("shown_index", sa.Float(), nullable=True),
        sa.Column("shown_total", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("arrived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("feedback_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("found_spot", sa.Boolean(), nullable=True),
        sa.Column(
            "record_id", sa.Integer(), sa.ForeignKey("parking_records.id", ondelete="SET NULL"), nullable=True
        ),
        sa.CheckConstraint("status IN ('active', 'arrived', 'completed', 'cancelled')", name="ck_trips_status"),
    )
    op.create_index("ix_trips_user_id", "trips", ["user_id"])
    op.create_index("ix_trips_region_id", "trips", ["region_id"])
    op.create_index("ix_trips_started_at", "trips", ["started_at"])


def downgrade() -> None:
    op.drop_table("trips")
    op.drop_table("parking_lots")
    op.drop_constraint("ck_parking_records_origin", "parking_records", type_="check")
    op.drop_column("parking_records", "origin")
