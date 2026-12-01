"""Add owner-managed accessory to firearm compatibility links.

Revision ID: b784130f7a7f
Revises: f62a19d30c84
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "b784130f7a7f"
down_revision = "f62a19d30c84"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "accessory_firearm_compatibilities",
        sa.Column("accessory_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("firearm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["accessory_id"], ["accessories.id"], ondelete="CASCADE",
            name="fk_accessory_firearm_compatibilities_accessory_id_accessories",
        ),
        sa.ForeignKeyConstraint(
            ["firearm_id"], ["firearms.id"], ondelete="CASCADE",
            name="fk_accessory_firearm_compatibilities_firearm_id_firearms",
        ),
        sa.PrimaryKeyConstraint(
            "accessory_id", "firearm_id",
            name="pk_accessory_firearm_compatibilities",
        ),
    )
    op.create_index(
        "ix_accessory_firearm_compatibilities_firearm_id",
        "accessory_firearm_compatibilities",
        ["firearm_id"],
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.execute(sa.text(
        "SELECT count(*) FROM accessory_firearm_compatibilities"
    )).scalar_one():
        raise RuntimeError(
            "Cannot downgrade accessory compatibility while compatibility links exist."
        )
    op.drop_index(
        "ix_accessory_firearm_compatibilities_firearm_id",
        table_name="accessory_firearm_compatibilities",
    )
    op.drop_table("accessory_firearm_compatibilities")
