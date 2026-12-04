import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DashboardQuote(Base):
    __tablename__ = "dashboard_quotes"
    __table_args__ = (
        CheckConstraint(
            "length(trim(quote)) > 0 AND length(quote) <= 2000",
            name="ck_dashboard_quotes_quote",
        ),
        CheckConstraint(
            "author IS NULL OR (length(trim(author)) > 0 AND length(author) <= 255)",
            name="ck_dashboard_quotes_author",
        ),
        CheckConstraint(
            "date IS NULL OR (length(trim(date)) > 0 AND length(date) <= 100)",
            name="ck_dashboard_quotes_date",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    quote: Mapped[str] = mapped_column(Text, nullable=False)
    author: Mapped[str | None] = mapped_column(String(255))
    quote_date: Mapped[str | None] = mapped_column("date", String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true", index=True)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )
    updated_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False,
    )
