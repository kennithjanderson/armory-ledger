"""Add Liberty & Legacy dashboard quotes and per-user display preference.

Revision ID: c3d91a6f2e40
Revises: b784130f7a7f
"""
from uuid import UUID

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql, sqlite


revision = "c3d91a6f2e40"
down_revision = "b784130f7a7f"
branch_labels = None
depends_on = None


INITIAL_QUOTES = (
    ("a0000000-0000-4000-8000-000000000001", "Liberty is inherited, not granted; preserved, not promised.", "Armory Ledger", "2026"),
    ("a0000000-0000-4000-8000-000000000002", "History remembers the struggle for liberty; responsibility preserves its legacy.", "Armory Ledger", "2026"),
    ("a0000000-0000-4000-8000-000000000003", "Freedom is not measured by the permissions of government, but by the rights of its people.", "Armory Ledger", "2026"),
    ("a0000000-0000-4000-8000-000000000004", "Rights do not cease to exist because they become inconvenient to those in power.", "Armory Ledger", "2026"),
    ("a0000000-0000-4000-8000-000000000005", "A free people inherit both the blessings of liberty and the responsibility to preserve them.", "Armory Ledger", "2026"),
    ("a0000000-0000-4000-8000-000000000006", "Preserve your history. Protect your privacy. Exercise your rights responsibly.", "Armory Ledger", "2026"),
    ("a0000000-0000-4000-8000-000000000007", "Governments are instituted among Men, deriving their just powers from the consent of the governed.", "Declaration of Independence", "July 4, 1776"),
    ("a0000000-0000-4000-8000-000000000008", "Secure the Blessings of Liberty to ourselves and our Posterity.", "United States Constitution", "September 17, 1787"),
    ("a0000000-0000-4000-8000-000000000009", "Prudence, indeed, will dictate that Governments long established should not be changed for light and transient causes.", "Declaration of Independence", "July 4, 1776"),
)


def seed_initial_quotes(bind) -> None:
    """Insert only missing seed IDs; never overwrite an existing quote row."""
    table = sa.table(
        "dashboard_quotes",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("quote", sa.Text()),
        sa.column("author", sa.String(255)),
        sa.column("date", sa.String(100)),
        sa.column("is_active", sa.Boolean()),
    )
    rows = [
        {"id": UUID(identifier), "quote": quote, "author": author, "date": date, "is_active": True}
        for identifier, quote, author, date in INITIAL_QUOTES
    ]
    if bind.dialect.name == "postgresql":
        statement = postgresql.insert(table).on_conflict_do_nothing(index_elements=["id"])
    elif bind.dialect.name == "sqlite":
        statement = sqlite.insert(table).on_conflict_do_nothing(index_elements=["id"])
    else:
        statement = sa.insert(table)
    # Execute one row at a time. Alembic's migration connection may wrap a
    # driver that does not reliably treat a list of UUID bind mappings as an
    # executemany operation (SQLite is used by our isolated migration tests).
    for row in rows:
        bind.execute(statement, row)


def upgrade() -> None:
    preference_column = sa.Column(
        "dashboard_quote_preference", sa.String(length=16), server_default="automatic", nullable=False,
    )
    if op.get_bind().dialect.name == "sqlite":
        with op.batch_alter_table("users") as batch:
            batch.add_column(preference_column)
            batch.create_check_constraint(
                "ck_users_dashboard_quote_preference",
                "dashboard_quote_preference IN ('automatic', 'page_load', 'disabled')",
            )
    else:
        op.add_column("users", preference_column)
        op.create_check_constraint(
            "ck_users_dashboard_quote_preference", "users",
            "dashboard_quote_preference IN ('automatic', 'page_load', 'disabled')",
        )
    op.create_table(
        "dashboard_quotes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("quote", sa.Text(), nullable=False),
        sa.Column("author", sa.String(length=255), nullable=True),
        sa.Column("date", sa.String(length=100), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("length(trim(quote)) > 0 AND length(quote) <= 2000", name="ck_dashboard_quotes_quote"),
        sa.CheckConstraint(
            "author IS NULL OR (length(trim(author)) > 0 AND length(author) <= 255)",
            name="ck_dashboard_quotes_author",
        ),
        sa.CheckConstraint(
            "date IS NULL OR (length(trim(date)) > 0 AND length(date) <= 100)",
            name="ck_dashboard_quotes_date",
        ),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_dashboard_quotes_is_active", "dashboard_quotes", ["is_active"])
    seed_initial_quotes(op.get_bind())


def downgrade() -> None:
    bind = op.get_bind()
    if bind.execute(sa.text("SELECT count(*) FROM dashboard_quotes")).scalar_one():
        raise RuntimeError("Cannot downgrade while dashboard quotations exist; export or remove them explicitly first.")
    if bind.execute(sa.text(
        "SELECT count(*) FROM users WHERE dashboard_quote_preference <> 'automatic'"
    )).scalar_one():
        raise RuntimeError("Cannot downgrade while users have saved dashboard quotation preferences.")
    op.drop_index("ix_dashboard_quotes_is_active", table_name="dashboard_quotes")
    op.drop_table("dashboard_quotes")
    if bind.dialect.name == "sqlite":
        with op.batch_alter_table("users") as batch:
            batch.drop_constraint("ck_users_dashboard_quote_preference", type_="check")
            batch.drop_column("dashboard_quote_preference")
    else:
        op.drop_constraint("ck_users_dashboard_quote_preference", "users", type_="check")
        op.drop_column("users", "dashboard_quote_preference")
