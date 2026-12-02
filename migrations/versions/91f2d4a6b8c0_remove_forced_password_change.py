"""Remove forced password change on next sign-in."""

from alembic import op
import sqlalchemy as sa


revision = "91f2d4a6b8c0"
down_revision = "f6e8a1b2c3d4"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_column("users", "must_change_password")


def downgrade():
    op.add_column(
        "users",
        sa.Column(
            "must_change_password",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
