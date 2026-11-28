"""Track the firearm an accessory was included with.

Revision ID: 7d21b4a6c903
Revises: 9a8f30d1c2e7
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "7d21b4a6c903"
down_revision = "9a8f30d1c2e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "accessories",
        sa.Column(
            "included_with_firearm_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.create_foreign_key(
        "fk_accessories_included_with_firearm_id_firearms",
        "accessories",
        "firearms",
        ["included_with_firearm_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_accessories_included_with_firearm_id",
        "accessories",
        ["included_with_firearm_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_accessories_included_with_firearm_id",
        table_name="accessories",
    )
    op.drop_constraint(
        "fk_accessories_included_with_firearm_id_firearms",
        "accessories",
        type_="foreignkey",
    )
    op.drop_column("accessories", "included_with_firearm_id")
