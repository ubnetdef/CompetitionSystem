"""Add scoreboard team visibility and audited score adjustments."""

from alembic import op
import sqlalchemy as sa


revision = "c9b12e4f6a31"
down_revision = "7a4d2c8e1f63"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "competition_teams",
        sa.Column(
            "hidden_from_scoreboard",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.alter_column(
        "competition_teams",
        "hidden_from_scoreboard",
        server_default=None,
    )
    op.create_table(
        "score_adjustments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("competition_id", sa.Integer(), nullable=False),
        sa.Column("team_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["competition_id"], ["competitions.id"]),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["team_id"], ["teams.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_score_adjustments_competition_id",
        "score_adjustments",
        ["competition_id"],
    )
    op.create_index(
        "ix_score_adjustments_team_id",
        "score_adjustments",
        ["team_id"],
    )


def downgrade():
    op.drop_index("ix_score_adjustments_team_id", table_name="score_adjustments")
    op.drop_index(
        "ix_score_adjustments_competition_id",
        table_name="score_adjustments",
    )
    op.drop_table("score_adjustments")
    op.drop_column("competition_teams", "hidden_from_scoreboard")
