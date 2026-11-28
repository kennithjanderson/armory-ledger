"""Add per-user background theme preference.

Revision ID: c8149f20a67b
Revises: b61a4e70c2d9
"""
from alembic import op
import sqlalchemy as sa


revision = "c8149f20a67b"
down_revision = "b61a4e70c2d9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column(
                "background_theme",
                sa.String(length=24),
                server_default="standard",
                nullable=False,
            )
        )
        batch_op.create_check_constraint(
            "ck_users_background_theme",
            "background_theme IN ('standard', 'powder_stained', 'freedom')",
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("ck_users_background_theme", type_="check")
        batch_op.drop_column("background_theme")
