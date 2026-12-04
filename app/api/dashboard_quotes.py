from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.csrf import require_csrf
from app.core.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.dashboard_quote import DashboardQuotePreferenceRequest
from app.services.dashboard_quote_service import active_dashboard_quotes, quote_projection


router = APIRouter(tags=["dashboard quotes"])


@router.get("/api/dashboard/quotes")
def dashboard_quote_feed(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    return {"quotes": [quote_projection(item) for item in active_dashboard_quotes(db)]}


@router.put("/api/settings/dashboard-quotes", dependencies=[Depends(require_csrf)])
def save_dashboard_quote_preference(
    payload: DashboardQuotePreferenceRequest,
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    current_user.dashboard_quote_preference = payload.preference
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"success": True, "preference": current_user.dashboard_quote_preference}
