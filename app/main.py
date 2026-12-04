from uuid import UUID
import random

from fastapi import Depends, FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware
from starlette.responses import RedirectResponse

from app.api.accessories import router as accessories_router
from app.api.ammunition import router as ammunition_router
from app.api.auth import router as auth_router
from app.api.firearms import router as firearms_router
from app.api.range import router as range_router
from app.api.reference import router as reference_router
from app.api.admin import router as admin_router
from app.api.about import router as about_router
from app.api.changelog import router as changelog_router
from app.api.sharing import router as sharing_router
from app.api.transfers import router as transfers_router
from app.api.help import router as help_router
from app.api.dashboard_quotes import router as dashboard_quotes_router

from app.core.admin_access import AdminAccessMiddleware
from app.core.maintenance import MaintenanceMiddleware
from app.core.csrf import csrf_token
from app.services.worker import lifespan
from app.api.operations import admin as operations_router, user_routes as notifications_router
from app.core.config import settings
from app.core.dependencies import get_current_user, get_db
from app.db.session import engine
from app.main_templates import templates

from app.models.accessory import Accessory
from app.models.ammo_lot import AmmoLot
from app.models.firearm import Firearm, FirearmStatus
from app.models.range_session import RangeSession
from app.models.user import User
from app.services.dashboard_quote_service import active_dashboard_quotes, quote_projection

from app.services.ammo_inventory_service import get_physical_inventory


app = FastAPI(
    lifespan=lifespan,
    title=settings.app_name,
    version=settings.app_version,
)


# SessionMiddleware is added last so the admin guard can read signed sessions.
app.add_middleware(AdminAccessMiddleware)
app.add_middleware(MaintenanceMiddleware)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    session_cookie="armory_ledger_session",
    https_only=True,
    same_site="lax",
)


PUBLIC_PATHS = {
    "/",
    "/auth/login",
    "/auth/callback",
    "/auth/popup-complete",
    "/health",
    "/changelog",
    "/about",
}


@app.exception_handler(HTTPException)
async def http_exception_handler(
    request: Request,
    exc: HTTPException,
):
    if exc.status_code == 401:
        return RedirectResponse(
            url="/",
            status_code=303,
        )

    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers,
    )


app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static",
)

app.include_router(auth_router)
app.include_router(firearms_router)
app.include_router(ammunition_router)
app.include_router(range_router)
app.include_router(accessories_router)
app.include_router(reference_router)
app.include_router(admin_router)
app.include_router(about_router)
app.include_router(changelog_router)
app.include_router(sharing_router)
app.include_router(transfers_router)
app.include_router(help_router)
app.include_router(dashboard_quotes_router)
app.include_router(operations_router)
app.include_router(notifications_router)


@app.get("/")
async def login_page(request: Request):
    if "user" in request.session:
        return RedirectResponse(
            url="/dashboard",
            status_code=303,
        )

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "app_name": settings.app_name,
            "app_version": settings.app_version,
        },
    )


@app.get("/dashboard")
async def dashboard(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    quote_rows = []
    selected_quote = None
    preference = current_user.dashboard_quote_preference
    if preference != "disabled":
        quote_rows = [quote_projection(item) for item in active_dashboard_quotes(db)]
        if quote_rows:
            selected_quote = random.choice(quote_rows)

    firearm_count = db.scalar(
        select(func.count())
        .select_from(Firearm)
        .where(
            Firearm.owner_id == current_user.id,
            Firearm.status == FirearmStatus.OWNED,
        )
    ) or 0

    accessory_count = db.scalar(
        select(func.coalesce(func.sum(Accessory.quantity), 0))
        .where(Accessory.owner_id == current_user.id)
    ) or 0

    range_session_count = db.scalar(
        select(func.count())
        .select_from(RangeSession)
        .where(RangeSession.owner_id == current_user.id)
    ) or 0

    ammo_lot_ids = db.scalars(
        select(AmmoLot.id)
        .where(AmmoLot.owner_id == current_user.id, AmmoLot.merged_into_lot_id.is_(None))
    ).all()

    rounds_on_hand = sum(
        get_physical_inventory(
            db,
            lot_id=lot_id,
        )
        for lot_id in ammo_lot_ids
    )

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "current_user": current_user,
            "is_admin": request.session["user"].get(
                "is_admin",
                False,
            ),
            "firearm_count": firearm_count,
            "rounds_on_hand": rounds_on_hand,
            "accessory_count": accessory_count,
            "range_session_count": range_session_count,
            "show_background_prompt": not current_user.background_theme_selected,
            "dashboard_quote_preference": preference,
            "dashboard_quotes": quote_rows,
            "dashboard_quote": selected_quote,
            "csrf_token": csrf_token(request),
        },
    )


@app.get("/health")
async def health():
    database_status = "connected"
    overall_status = "healthy"

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        database_status = "unavailable"
        overall_status = "degraded"

    return {
        "status": overall_status,
        "application": settings.app_name,
        "database": database_status,
        "version": settings.app_version,
    }
