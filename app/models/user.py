import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "background_theme IN ('standard', 'powder_stained', 'freedom')",
            name="ck_users_background_theme",
        ),
        CheckConstraint(
            "dashboard_quote_preference IN ('automatic', 'page_load', 'disabled')",
            name="ck_users_dashboard_quote_preference",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    oidc_subject: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )

    email: Mapped[str] = mapped_column(
        String(320),
        nullable=False,
    )

    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    backup_success_in_app: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    backup_success_email: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    restore_initiated_in_app: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    restore_initiated_email: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    ammo_notifications_in_app: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    ammo_notifications_email: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    background_theme: Mapped[str] = mapped_column(
        String(24), nullable=False, default="standard", server_default="standard"
    )
    background_theme_selected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    dashboard_quote_preference: Mapped[str] = mapped_column(
        String(16), nullable=False, default="automatic", server_default="automatic",
    )

    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
