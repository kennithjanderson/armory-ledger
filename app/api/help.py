from fastapi import APIRouter, Depends, Request

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.main_templates import templates
from app.models.user import User

router = APIRouter()


@router.get("/help")
def help_guide(request: Request, current_user: User = Depends(get_current_user)):
    """Render the authenticated, self-paced application guide."""
    session_user = request.session.get("user")
    is_admin = (
        isinstance(session_user, dict)
        and session_user.get("is_admin") is True
        and current_user.is_admin
    )
    return templates.TemplateResponse(
        request=request,
        name="help.html",
        context={
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "current_user": current_user,
            "is_admin": is_admin,
        },
    )
