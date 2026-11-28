"""Track whether a user has confirmed a background choice.

Revision ID: 9a8f30d1c2e7
Revises: c8149f20a67b
"""
from alembic import op
import sqlalchemy as sa


revision = "9a8f30d1c2e7"
down_revision = "c8149f20a67b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "background_theme_selected",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
    )
    # Preserve an already chosen non-default theme. Existing default values
    # cannot be distinguished from unselected accounts and will be prompted.
    op.execute(
        "UPDATE users SET background_theme_selected = true "
        "WHERE background_theme <> 'standard'"
    )


def downgrade() -> None:
    op.drop_column("users", "background_theme_selected")
