"""Distinguish recycling containers from staffed or scheduled collection points."""

import sqlalchemy as sa
from alembic import op

revision = "0008_collection_point_type"
down_revision = "0007_photo_recognition"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "collection_points",
        sa.Column("point_type", sa.String(20), server_default="collection_point", nullable=False),
    )
    op.create_check_constraint(
        "ck_collection_point_type", "collection_points",
        "point_type IN ('collection_point', 'recycling_bin')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_collection_point_type", "collection_points", type_="check")
    op.drop_column("collection_points", "point_type")
