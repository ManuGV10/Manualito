"""Manual summaries persistidos y versionados

Revision ID: 1f4c9a8e5b72
Revises: ba9a1a702f3b
Create Date: 2026-05-01 18:45:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "1f4c9a8e5b72"
down_revision: Union[str, Sequence[str], None] = "ba9a1a702f3b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "manual_summaries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("manual_id", sa.Integer(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("objective", sa.Text(), nullable=True),
        sa.Column("setup", sa.Text(), nullable=True),
        sa.Column("turn_flow", sa.Text(), nullable=True),
        sa.Column("scoring_or_win_condition", sa.Text(), nullable=True),
        sa.Column("important_rules", sa.JSON(), nullable=False),
        sa.Column("ambiguities_or_missing_info", sa.JSON(), nullable=False),
        sa.Column("rag_index_version", sa.Integer(), nullable=False),
        sa.Column("rag_last_indexed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("summary_version", sa.Integer(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["manual_id"], ["manuals.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("manual_id"),
    )
    op.create_index(op.f("ix_manual_summaries_id"), "manual_summaries", ["id"], unique=False)
    op.create_index(
        op.f("ix_manual_summaries_manual_id"),
        "manual_summaries",
        ["manual_id"],
        unique=True,
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_index(op.f("ix_manual_summaries_manual_id"), table_name="manual_summaries")
    op.drop_index(op.f("ix_manual_summaries_id"), table_name="manual_summaries")
    op.drop_table("manual_summaries")
