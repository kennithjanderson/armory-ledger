import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.accessory_firearm_compatibility import accessory_firearm_compatibilities


class Accessory(Base):
    __tablename__ = "accessories"
    __table_args__ = (
        CheckConstraint(
            "purchase_price IS NULL OR purchase_price >= 0",
            name="ck_accessories_purchase_price_nonnegative",
        ),
        CheckConstraint(
            "(purchase_price IS NULL AND purchase_currency IS NULL) OR "
            "(purchase_price IS NOT NULL AND purchase_currency IS NOT NULL "
            "AND purchase_currency ~ '^[A-Z]{3}$')",
            name="ck_accessories_purchase_price_currency",
        ),
        CheckConstraint(
            "ownership_status IN ('owned', 'sold', 'given')",
            name="ck_accessories_ownership_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    manufacturer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    firearm_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("firearms.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    included_with_firearm_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("firearms.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )

    model: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    serial_number: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    purchase_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    purchase_currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    ownership_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="owned", server_default="owned",
    )

    purchase_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    purchase_location: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    storage_location: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    owner = relationship("User")
    manufacturer = relationship("Organization")
    firearm = relationship("Firearm", foreign_keys=[firearm_id])
    included_with_firearm = relationship(
        "Firearm", foreign_keys=[included_with_firearm_id]
    )
    compatible_firearms = relationship(
        "Firearm",
        secondary=accessory_firearm_compatibilities,
        back_populates="compatible_accessories",
    )
