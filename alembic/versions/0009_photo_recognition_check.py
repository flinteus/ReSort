"""Require material validation before confirming an uploaded photo."""

import sqlalchemy as sa
from alembic import op

revision = "0009_photo_recognition_check"
down_revision = "0008_collection_point_type"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "photos",
        sa.Column("recognition_checked", sa.Boolean(), server_default=sa.false(), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("photos", "recognition_checked")
