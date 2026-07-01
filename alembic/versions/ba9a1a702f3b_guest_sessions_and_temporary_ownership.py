"""Guest sessions y ownership temporal de manuales

Revision ID: ba9a1a702f3b
Revises: 4cdd6b10d4f9
Create Date: 2026-04-22 21:30:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "ba9a1a702f3b"
down_revision: Union[str, Sequence[str], None] = "4cdd6b10d4f9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "guest_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_token_hash", sa.String(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("manuals_created_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("questions_asked_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_token_hash"),
    )
    op.create_index(op.f("ix_guest_sessions_id"), "guest_sessions", ["id"], unique=False)
    op.create_index(
        op.f("ix_guest_sessions_session_token_hash"),
        "guest_sessions",
        ["session_token_hash"],
        unique=True,
    )
    op.create_index(op.f("ix_guest_sessions_expires_at"), "guest_sessions", ["expires_at"], unique=False)

    op.add_column("manuals", sa.Column("guest_session_id", sa.Integer(), nullable=True))
    op.create_index(op.f("ix_manuals_guest_session_id"), "manuals", ["guest_session_id"], unique=False)
    op.create_foreign_key(
        "fk_manuals_guest_session_id_guest_sessions",
        "manuals",
        "guest_sessions",
        ["guest_session_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_constraint("fk_manuals_guest_session_id_guest_sessions", "manuals", type_="foreignkey")
    op.drop_index(op.f("ix_manuals_guest_session_id"), table_name="manuals")
    op.drop_column("manuals", "guest_session_id")

    op.drop_index(op.f("ix_guest_sessions_expires_at"), table_name="guest_sessions")
    op.drop_index(op.f("ix_guest_sessions_session_token_hash"), table_name="guest_sessions")
    op.drop_index(op.f("ix_guest_sessions_id"), table_name="guest_sessions")
    op.drop_table("guest_sessions")
