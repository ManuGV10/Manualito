"""Historial persistente y reportes básicos de respuestas

Revision ID: 2e7b4c2f9d13
Revises: 1f4c9a8e5b72
Create Date: 2026-05-01 20:35:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "2e7b4c2f9d13"
down_revision: Union[str, Sequence[str], None] = "1f4c9a8e5b72"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "manual_question_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("manual_id", sa.Integer(), nullable=False),
        sa.Column("manual_title", sa.String(), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("insufficient_context", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("sources_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["manual_id"], ["manuals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_manual_question_history_id"), "manual_question_history", ["id"], unique=False)
    op.create_index(op.f("ix_manual_question_history_manual_id"), "manual_question_history", ["manual_id"], unique=False)
    op.create_index(op.f("ix_manual_question_history_user_id"), "manual_question_history", ["user_id"], unique=False)

    op.create_table(
        "manual_answer_reports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("history_entry_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("manual_id", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["history_entry_id"], ["manual_question_history.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["manual_id"], ["manuals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_manual_answer_reports_history_entry_id"), "manual_answer_reports", ["history_entry_id"], unique=False)
    op.create_index(op.f("ix_manual_answer_reports_id"), "manual_answer_reports", ["id"], unique=False)
    op.create_index(op.f("ix_manual_answer_reports_manual_id"), "manual_answer_reports", ["manual_id"], unique=False)
    op.create_index(op.f("ix_manual_answer_reports_user_id"), "manual_answer_reports", ["user_id"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_index(op.f("ix_manual_answer_reports_user_id"), table_name="manual_answer_reports")
    op.drop_index(op.f("ix_manual_answer_reports_manual_id"), table_name="manual_answer_reports")
    op.drop_index(op.f("ix_manual_answer_reports_id"), table_name="manual_answer_reports")
    op.drop_index(op.f("ix_manual_answer_reports_history_entry_id"), table_name="manual_answer_reports")
    op.drop_table("manual_answer_reports")

    op.drop_index(op.f("ix_manual_question_history_user_id"), table_name="manual_question_history")
    op.drop_index(op.f("ix_manual_question_history_manual_id"), table_name="manual_question_history")
    op.drop_index(op.f("ix_manual_question_history_id"), table_name="manual_question_history")
    op.drop_table("manual_question_history")
