"""Require password change for reset accounts."""

from alembic import op
import sqlalchemy as sa


revision = "f6e8a1b2c3d4"
down_revision = "d4a9c7e21b63"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "users",
        sa.Column(
            "must_change_password",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.alter_column("users", "must_change_password", server_default=None)


def downgrade():
    op.drop_column("users", "must_change_password")
