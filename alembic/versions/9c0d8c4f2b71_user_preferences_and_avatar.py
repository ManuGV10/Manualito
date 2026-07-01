"""Preferencias persistidas y avatar de usuario

Revision ID: 9c0d8c4f2b71
Revises: 2e7b4c2f9d13
Create Date: 2026-05-18 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9c0d8c4f2b71"
down_revision: Union[str, Sequence[str], None] = "2e7b4c2f9d13"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        "users",
        sa.Column("preferred_language", sa.String(), nullable=False, server_default="es"),
    )
    op.add_column(
        "users",
        sa.Column("preferred_theme", sa.String(), nullable=False, server_default="system"),
    )
    op.add_column(
        "users",
        sa.Column("avatar_path", sa.String(), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_column("users", "avatar_path")
    op.drop_column("users", "preferred_theme")
    op.drop_column("users", "preferred_language")
