"""Store the recognized material and object name on a private photo."""

import sqlalchemy as sa
from alembic import op

revision = "0007_photo_recognition"
down_revision = "0006_sorting_progress"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("photos", sa.Column("recognized_material", sa.String(50), nullable=True))
    op.add_column("photos", sa.Column("recognized_item", sa.String(200), nullable=True))


def downgrade() -> None:
    op.drop_column("photos", "recognized_item")
    op.drop_column("photos", "recognized_material")
