from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dashboard_quote import DashboardQuote
from app.schemas.dashboard_quote import DashboardQuoteRequest


def active_dashboard_quotes(db: Session) -> list[DashboardQuote]:
    return db.scalars(
        select(DashboardQuote)
        .where(DashboardQuote.is_active.is_(True))
        .order_by(DashboardQuote.id)
    ).all()


def quote_projection(quote: DashboardQuote) -> dict[str, str | None]:
    """Allowlist dashboard copy; omit editor and administration metadata."""
    return {
        "id": str(quote.id),
        "quote": quote.quote,
        "author": quote.author,
        "date": quote.quote_date,
    }


def save_dashboard_quote(
    db: Session,
    payload: DashboardQuoteRequest,
    actor_user_id,
    quote: DashboardQuote | None = None,
) -> DashboardQuote:
    if quote is None:
        quote = DashboardQuote(created_by_user_id=actor_user_id)
        db.add(quote)
    quote.quote = payload.quote
    quote.author = payload.author
    quote.quote_date = payload.date
    quote.is_active = payload.is_active
    quote.updated_by_user_id = actor_user_id
    try:
        db.commit()
        db.refresh(quote)
    except Exception:
        db.rollback()
        raise
    return quote


def delete_dashboard_quote(db: Session, quote: DashboardQuote) -> None:
    try:
        db.delete(quote)
        db.commit()
    except Exception:
        db.rollback()
        raise
