"""inicial: extensão postgis e tabela parking_measurements

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-09
"""
from typing import Sequence, Union

import sqlalchemy as sa
from geoalchemy2 import Geometry

from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Habilita o PostGIS antes de qualquer coluna geométrica.
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "parking_measurements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "source",
            sa.String(length=20),
            nullable=False,
            server_default="crowdsensing",
        ),
        sa.Column(
            "location",
            # spatial_index=False: o índice é criado manualmente abaixo,
            # para controlar o nome e evitar índice duplicado.
            Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column(
            "reported_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    # Índice espacial GiST — essencial para as consultas de proximidade.
    op.create_index(
        "idx_parking_measurements_location",
        "parking_measurements",
        ["location"],
        postgresql_using="gist",
    )


def downgrade() -> None:
    op.drop_index(
        "idx_parking_measurements_location",
        table_name="parking_measurements",
    )
    op.drop_table("parking_measurements")
