"""Add accepted inventory transfers and acquisition cost records.

Revision ID: f62a19d30c84
Revises: 7d21b4a6c903
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "f62a19d30c84"
down_revision = "7d21b4a6c903"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("firearms", sa.Column("inherited_rounds_fired", sa.Integer(), server_default="0", nullable=False))
    op.create_check_constraint(
        "ck_firearms_inherited_rounds_nonnegative", "firearms", "inherited_rounds_fired >= 0"
    )

    op.add_column("accessories", sa.Column("purchase_price", sa.Numeric(12, 2), nullable=True))
    op.add_column("accessories", sa.Column("purchase_currency", sa.String(3), nullable=True))
    op.add_column("accessories", sa.Column("ownership_status", sa.String(16), server_default="owned", nullable=False))
    op.create_check_constraint(
        "ck_accessories_purchase_price_nonnegative", "accessories",
        "purchase_price IS NULL OR purchase_price >= 0",
    )
    op.create_check_constraint(
        "ck_accessories_purchase_price_currency", "accessories",
        "(purchase_price IS NULL AND purchase_currency IS NULL) OR "
        "(purchase_price IS NOT NULL AND purchase_currency IS NOT NULL "
        "AND purchase_currency ~ '^[A-Z]{3}$')",
    )
    op.create_check_constraint(
        "ck_accessories_ownership_status", "accessories",
        "ownership_status IN ('owned', 'sold', 'given')",
    )

    op.add_column("ammo_inventory_transactions", sa.Column("total_price", sa.Numeric(12, 2), nullable=True))
    op.add_column("ammo_inventory_transactions", sa.Column("price_currency", sa.String(3), nullable=True))
    op.create_check_constraint(
        "ck_ammo_transactions_total_price_nonnegative", "ammo_inventory_transactions",
        "total_price IS NULL OR total_price >= 0",
    )
    op.create_check_constraint(
        "ck_ammo_transactions_total_price_currency", "ammo_inventory_transactions",
        "(total_price IS NULL AND price_currency IS NULL) OR "
        "(total_price IS NOT NULL AND price_currency IS NOT NULL "
        "AND price_currency ~ '^[A-Z]{3}$')",
    )

    op.create_table(
        "inventory_transfers",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sender_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("recipient_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('pending', 'accepted', 'rejected', 'cancelled')", name="ck_inventory_transfers_status"),
        sa.CheckConstraint("sender_id <> recipient_id", name="ck_inventory_transfers_not_self"),
        sa.ForeignKeyConstraint(["sender_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["recipient_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_inventory_transfers_sender_id", "inventory_transfers", ["sender_id"])
    op.create_index("ix_inventory_transfers_recipient_id", "inventory_transfers", ["recipient_id"])
    op.create_index("ix_inventory_transfers_sender_status", "inventory_transfers", ["sender_id", "status"])
    op.create_index("ix_inventory_transfers_recipient_status", "inventory_transfers", ["recipient_id", "status"])

    op.create_table(
        "inventory_transfer_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("transfer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("item_type", sa.String(length=16), nullable=False),
        sa.Column("source_firearm_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source_accessory_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source_ammo_lot_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("recipient_firearm_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("recipient_accessory_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("recipient_ammo_lot_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("price_mode", sa.String(length=16), server_default="total", nullable=False),
        sa.Column("entered_price", sa.Numeric(12, 2), nullable=False),
        sa.Column("total_price", sa.Numeric(12, 2), nullable=False),
        sa.Column("price_currency", sa.String(length=3), server_default="USD", nullable=False),
        sa.Column("item_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("item_type IN ('firearm', 'ammunition', 'accessory')", name="ck_inventory_transfer_items_type"),
        sa.CheckConstraint(
            "(item_type = 'firearm' AND source_firearm_id IS NOT NULL AND source_accessory_id IS NULL AND source_ammo_lot_id IS NULL) OR "
            "(item_type = 'accessory' AND source_accessory_id IS NOT NULL AND source_firearm_id IS NULL AND source_ammo_lot_id IS NULL) OR "
            "(item_type = 'ammunition' AND source_ammo_lot_id IS NOT NULL AND source_firearm_id IS NULL AND source_accessory_id IS NULL)",
            name="ck_inventory_transfer_items_source_shape",
        ),
        sa.CheckConstraint("quantity > 0", name="ck_inventory_transfer_items_quantity_positive"),
        sa.CheckConstraint("item_type <> 'firearm' OR quantity = 1", name="ck_inventory_transfer_items_firearm_quantity_one"),
        sa.CheckConstraint("price_mode IN ('total', 'per_round')", name="ck_inventory_transfer_items_price_mode"),
        sa.CheckConstraint("price_mode = 'total' OR item_type = 'ammunition'", name="ck_inventory_transfer_items_pricing_mode_type"),
        sa.CheckConstraint("entered_price >= 0 AND total_price >= 0", name="ck_inventory_transfer_items_price_nonnegative"),
        sa.CheckConstraint(
            "(price_mode = 'total' AND total_price = entered_price) OR "
            "(price_mode = 'per_round' AND total_price = entered_price * quantity)",
            name="ck_inventory_transfer_items_price_calculation",
        ),
        sa.CheckConstraint("price_currency ~ '^[A-Z]{3}$'", name="ck_inventory_transfer_items_currency"),
        sa.CheckConstraint("jsonb_typeof(item_snapshot) = 'object'", name="ck_inventory_transfer_items_snapshot_object"),
        sa.CheckConstraint(
            "(recipient_firearm_id IS NULL AND recipient_accessory_id IS NULL AND recipient_ammo_lot_id IS NULL) OR "
            "(item_type = 'firearm' AND recipient_firearm_id IS NOT NULL AND recipient_accessory_id IS NULL AND recipient_ammo_lot_id IS NULL) OR "
            "(item_type = 'accessory' AND recipient_accessory_id IS NOT NULL AND recipient_firearm_id IS NULL AND recipient_ammo_lot_id IS NULL) OR "
            "(item_type = 'ammunition' AND recipient_ammo_lot_id IS NOT NULL AND recipient_firearm_id IS NULL AND recipient_accessory_id IS NULL)",
            name="ck_inventory_transfer_items_recipient_shape",
        ),
        sa.ForeignKeyConstraint(["transfer_id"], ["inventory_transfers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_firearm_id"], ["firearms.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["source_accessory_id"], ["accessories.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["source_ammo_lot_id"], ["ammo_lots.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["recipient_firearm_id"], ["firearms.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["recipient_accessory_id"], ["accessories.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["recipient_ammo_lot_id"], ["ammo_lots.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_inventory_transfer_items_transfer_id", "inventory_transfer_items", ["transfer_id"])
    op.create_index("ix_inventory_transfer_items_source_firearm_id", "inventory_transfer_items", ["source_firearm_id"])
    op.create_index("ix_inventory_transfer_items_source_accessory_id", "inventory_transfer_items", ["source_accessory_id"])
    op.create_index("ix_inventory_transfer_items_source_ammo_lot_id", "inventory_transfer_items", ["source_ammo_lot_id"])

    op.create_table(
        "inventory_transfer_audit_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("transfer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("action", sa.String(length=16), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("action IN ('created', 'accepted', 'rejected', 'cancelled')", name="ck_inventory_transfer_audit_action"),
        sa.ForeignKeyConstraint(["transfer_id"], ["inventory_transfers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_inventory_transfer_audit_events_transfer_id", "inventory_transfer_audit_events", ["transfer_id"])
    op.create_index("ix_inventory_transfer_audit_events_actor_user_id", "inventory_transfer_audit_events", ["actor_user_id"])


def downgrade() -> None:
    bind = op.get_bind()
    has_new_data = bind.execute(sa.text("""
        SELECT
            (SELECT count(*) FROM inventory_transfers) > 0
            OR (SELECT count(*) FROM firearms WHERE inherited_rounds_fired <> 0) > 0
            OR (SELECT count(*) FROM accessories
                WHERE purchase_price IS NOT NULL OR ownership_status <> 'owned') > 0
            OR (SELECT count(*) FROM ammo_inventory_transactions WHERE total_price IS NOT NULL) > 0
    """)).scalar_one()
    if has_new_data:
        raise RuntimeError(
            "Cannot downgrade v0.1.7 transfers: transfer history, inherited rounds, "
            "or purchase prices would be lost."
        )

    op.drop_index("ix_inventory_transfer_audit_events_actor_user_id", table_name="inventory_transfer_audit_events")
    op.drop_index("ix_inventory_transfer_audit_events_transfer_id", table_name="inventory_transfer_audit_events")
    op.drop_table("inventory_transfer_audit_events")
    op.drop_index("ix_inventory_transfer_items_source_ammo_lot_id", table_name="inventory_transfer_items")
    op.drop_index("ix_inventory_transfer_items_source_accessory_id", table_name="inventory_transfer_items")
    op.drop_index("ix_inventory_transfer_items_source_firearm_id", table_name="inventory_transfer_items")
    op.drop_index("ix_inventory_transfer_items_transfer_id", table_name="inventory_transfer_items")
    op.drop_table("inventory_transfer_items")
    op.drop_index("ix_inventory_transfers_recipient_status", table_name="inventory_transfers")
    op.drop_index("ix_inventory_transfers_sender_status", table_name="inventory_transfers")
    op.drop_index("ix_inventory_transfers_recipient_id", table_name="inventory_transfers")
    op.drop_index("ix_inventory_transfers_sender_id", table_name="inventory_transfers")
    op.drop_table("inventory_transfers")
    op.drop_constraint("ck_ammo_transactions_total_price_currency", "ammo_inventory_transactions", type_="check")
    op.drop_constraint("ck_ammo_transactions_total_price_nonnegative", "ammo_inventory_transactions", type_="check")
    op.drop_column("ammo_inventory_transactions", "price_currency")
    op.drop_column("ammo_inventory_transactions", "total_price")
    op.drop_constraint("ck_accessories_ownership_status", "accessories", type_="check")
    op.drop_constraint("ck_accessories_purchase_price_currency", "accessories", type_="check")
    op.drop_constraint("ck_accessories_purchase_price_nonnegative", "accessories", type_="check")
    op.drop_column("accessories", "ownership_status")
    op.drop_column("accessories", "purchase_currency")
    op.drop_column("accessories", "purchase_price")
    op.drop_constraint("ck_firearms_inherited_rounds_nonnegative", "firearms", type_="check")
    op.drop_column("firearms", "inherited_rounds_fired")
