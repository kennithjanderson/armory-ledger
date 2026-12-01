"""Many-to-many links between owner accessories and compatible firearms."""

from sqlalchemy import Column, ForeignKey, Table
from sqlalchemy.dialects.postgresql import UUID

from app.db.base import Base


accessory_firearm_compatibilities = Table(
    "accessory_firearm_compatibilities",
    Base.metadata,
    Column(
        "accessory_id",
        UUID(as_uuid=True),
        ForeignKey("accessories.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "firearm_id",
        UUID(as_uuid=True),
        ForeignKey("firearms.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)
