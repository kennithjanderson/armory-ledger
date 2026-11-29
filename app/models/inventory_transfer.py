"""Owner-directed inventory transfer requests and immutable item snapshots."""
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Index,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class InventoryTransfer(Base):
    __tablename__ = "inventory_transfers"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'accepted', 'rejected', 'cancelled')",
            name="ck_inventory_transfers_status",
        ),
        CheckConstraint("sender_id <> recipient_id", name="ck_inventory_transfers_not_self"),
        Index("ix_inventory_transfers_sender_status", "sender_id", "status"),
        Index("ix_inventory_transfers_recipient_status", "recipient_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sender_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True,
    )
    recipient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True,
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending", server_default="pending")
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    sender = relationship("User", foreign_keys=[sender_id])
    recipient = relationship("User", foreign_keys=[recipient_id])
    items = relationship(
        "InventoryTransferItem", back_populates="transfer",
        order_by="(InventoryTransferItem.created_at, InventoryTransferItem.id)",
    )


class InventoryTransferItem(Base):
    __tablename__ = "inventory_transfer_items"
    __table_args__ = (
        CheckConstraint(
            "item_type IN ('firearm', 'ammunition', 'accessory')",
            name="ck_inventory_transfer_items_type",
        ),
        CheckConstraint(
            "(item_type = 'firearm' AND source_firearm_id IS NOT NULL "
            "AND source_accessory_id IS NULL AND source_ammo_lot_id IS NULL) OR "
            "(item_type = 'accessory' AND source_accessory_id IS NOT NULL "
            "AND source_firearm_id IS NULL AND source_ammo_lot_id IS NULL) OR "
            "(item_type = 'ammunition' AND source_ammo_lot_id IS NOT NULL "
            "AND source_firearm_id IS NULL AND source_accessory_id IS NULL)",
            name="ck_inventory_transfer_items_source_shape",
        ),
        CheckConstraint("quantity > 0", name="ck_inventory_transfer_items_quantity_positive"),
        CheckConstraint("item_type <> 'firearm' OR quantity = 1", name="ck_inventory_transfer_items_firearm_quantity_one"),
        CheckConstraint("price_mode IN ('total', 'per_round')", name="ck_inventory_transfer_items_price_mode"),
        CheckConstraint("price_mode = 'total' OR item_type = 'ammunition'", name="ck_inventory_transfer_items_pricing_mode_type"),
        CheckConstraint("entered_price >= 0 AND total_price >= 0", name="ck_inventory_transfer_items_price_nonnegative"),
        CheckConstraint(
            "(price_mode = 'total' AND total_price = entered_price) OR "
            "(price_mode = 'per_round' AND total_price = entered_price * quantity)",
            name="ck_inventory_transfer_items_price_calculation",
        ),
        CheckConstraint("price_currency ~ '^[A-Z]{3}$'", name="ck_inventory_transfer_items_currency"),
        CheckConstraint("jsonb_typeof(item_snapshot) = 'object'", name="ck_inventory_transfer_items_snapshot_object"),
        CheckConstraint(
            "(recipient_firearm_id IS NULL AND recipient_accessory_id IS NULL AND recipient_ammo_lot_id IS NULL) OR "
            "(item_type = 'firearm' AND recipient_firearm_id IS NOT NULL "
            "AND recipient_accessory_id IS NULL AND recipient_ammo_lot_id IS NULL) OR "
            "(item_type = 'accessory' AND recipient_accessory_id IS NOT NULL "
            "AND recipient_firearm_id IS NULL AND recipient_ammo_lot_id IS NULL) OR "
            "(item_type = 'ammunition' AND recipient_ammo_lot_id IS NOT NULL "
            "AND recipient_firearm_id IS NULL AND recipient_accessory_id IS NULL)",
            name="ck_inventory_transfer_items_recipient_shape",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transfer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("inventory_transfers.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    item_type: Mapped[str] = mapped_column(String(16), nullable=False)
    source_firearm_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("firearms.id", ondelete="RESTRICT"), nullable=True)
    source_accessory_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("accessories.id", ondelete="RESTRICT"), nullable=True)
    source_ammo_lot_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("ammo_lots.id", ondelete="RESTRICT"), nullable=True)
    recipient_firearm_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("firearms.id", ondelete="SET NULL"), nullable=True)
    recipient_accessory_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("accessories.id", ondelete="SET NULL"), nullable=True)
    recipient_ammo_lot_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("ammo_lots.id", ondelete="SET NULL"), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    price_mode: Mapped[str] = mapped_column(String(16), nullable=False, default="total", server_default="total")
    entered_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    price_currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD", server_default="USD")
    item_snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    transfer = relationship("InventoryTransfer", back_populates="items")
    source_firearm = relationship("Firearm", foreign_keys=[source_firearm_id])
    source_accessory = relationship("Accessory", foreign_keys=[source_accessory_id])
    source_ammo_lot = relationship("AmmoLot", foreign_keys=[source_ammo_lot_id])
    recipient_firearm = relationship("Firearm", foreign_keys=[recipient_firearm_id])
    recipient_accessory = relationship("Accessory", foreign_keys=[recipient_accessory_id])
    recipient_ammo_lot = relationship("AmmoLot", foreign_keys=[recipient_ammo_lot_id])


class InventoryTransferAuditEvent(Base):
    __tablename__ = "inventory_transfer_audit_events"
    __table_args__ = (
        CheckConstraint(
            "action IN ('created', 'accepted', 'rejected', 'cancelled')",
            name="ck_inventory_transfer_audit_action",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transfer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("inventory_transfers.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True,
    )
    action: Mapped[str] = mapped_column(String(16), nullable=False)
    details: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
