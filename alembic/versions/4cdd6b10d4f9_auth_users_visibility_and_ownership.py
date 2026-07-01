"""Auth, users, ownership y visibilidad de manuales

Revision ID: 4cdd6b10d4f9
Revises: 77debbd3d1af
Create Date: 2026-04-22 15:30:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "4cdd6b10d4f9"
down_revision: Union[str, Sequence[str], None] = "77debbd3d1af"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_id"), "users", ["id"], unique=False)

    manualvisibility = postgresql.ENUM(
        "TEMPORARY",
        "PRIVATE",
        "PUBLIC",
        name="manualvisibility",
    )
    manualvisibility.create(op.get_bind(), checkfirst=True)

    op.add_column("manuals", sa.Column("owner_id", sa.Integer(), nullable=True))
    op.create_index(op.f("ix_manuals_owner_id"), "manuals", ["owner_id"], unique=False)
    op.create_foreign_key(
        "fk_manuals_owner_id_users",
        "manuals",
        "users",
        ["owner_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.add_column(
        "manuals",
        sa.Column(
            "visibility",
            manualvisibility,
            nullable=False,
            server_default="PUBLIC",
        ),
    )
    op.create_index(op.f("ix_manuals_visibility"), "manuals", ["visibility"], unique=False)
    op.alter_column("manuals", "visibility", server_default="PRIVATE")


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_index(op.f("ix_manuals_visibility"), table_name="manuals")
    op.drop_column("manuals", "visibility")

    op.drop_constraint("fk_manuals_owner_id_users", "manuals", type_="foreignkey")
    op.drop_index(op.f("ix_manuals_owner_id"), table_name="manuals")
    op.drop_column("manuals", "owner_id")

    op.drop_index(op.f("ix_users_id"), table_name="users")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")

    manualvisibility = postgresql.ENUM(
        "TEMPORARY",
        "PRIVATE",
        "PUBLIC",
        name="manualvisibility",
    )
    manualvisibility.drop(op.get_bind(), checkfirst=True)
