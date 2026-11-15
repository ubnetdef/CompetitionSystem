"""Store encrypted Discord webhook settings in platform controls."""

from alembic import op
import sqlalchemy as sa


revision = "d4a9c7e21b63"
down_revision = "c9b12e4f6a31"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "platform_settings",
        sa.Column("discord_store_webhook_encrypted", sa.Text(), nullable=True),
    )
    op.add_column(
        "platform_settings",
        sa.Column("discord_store_role_id", sa.String(length=32), nullable=True),
    )


def downgrade():
    op.drop_column("platform_settings", "discord_store_role_id")
    op.drop_column("platform_settings", "discord_store_webhook_encrypted")
