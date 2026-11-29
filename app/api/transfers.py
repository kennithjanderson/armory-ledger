"""Private inventory transfer requests and recipient acceptance."""
from typing import Literal
from uuid import UUID
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.config import settings
from app.core.csrf import csrf_token, require_csrf
from app.core.dependencies import get_current_user, get_db
from app.main_templates import templates
from app.models.accessory import Accessory
from app.models.ammo_lot import AmmoLot
from app.models.ammo_product import AmmoProduct
from app.models.ammo_brand import AmmoBrand
from app.models.firearm import Firearm, FirearmStatus
from app.models.inventory_transfer import InventoryTransfer
from app.models.user import User
from app.services.ammo_inventory_service import get_physical_inventory
from app.services import inventory_transfer_service as transfers


router = APIRouter()


class TransferItemBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_type: Literal["firearm", "ammunition", "accessory"]
    record_id: UUID
    quantity: int = Field(default=1, ge=1, le=2_147_483_647)
    price_mode: Literal["total", "per_round"] = "total"
    price_value: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
    include_notes: bool = False


class TransferCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    recipient: str = Field(min_length=1, max_length=320)
    message: str | None = Field(default=None, max_length=2000)
    items: list[TransferItemBody] = Field(min_length=1, max_length=50)


def _context(request: Request, user: User, **extra):
    return {
        "app_name": settings.app_name,
        "app_version": settings.app_version,
        "current_user": user,
        "is_admin": user.is_admin,
        **extra,
    }


@router.get("/transfers")
def transfer_list(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(InventoryTransfer)
        .options(
            joinedload(InventoryTransfer.sender),
            joinedload(InventoryTransfer.recipient),
            selectinload(InventoryTransfer.items),
        )
        .where(or_(InventoryTransfer.sender_id == user.id, InventoryTransfer.recipient_id == user.id))
        .order_by(InventoryTransfer.created_at.desc(), InventoryTransfer.id)
    ).unique().all()
    return templates.TemplateResponse(
        request=request,
        name="transfers/list.html",
        context=_context(request, user, transfers=rows),
    )


@router.get("/transfers/new")
def transfer_new(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    firearms = db.scalars(
        select(Firearm).options(joinedload(Firearm.manufacturer), joinedload(Firearm.caliber))
        .where(Firearm.owner_id == user.id, Firearm.status == FirearmStatus.OWNED)
        .order_by(Firearm.model, Firearm.id)
    ).unique().all()
    accessories = db.scalars(
        select(Accessory).options(joinedload(Accessory.manufacturer), joinedload(Accessory.firearm),
                                  joinedload(Accessory.included_with_firearm))
        .where(Accessory.owner_id == user.id, Accessory.ownership_status == "owned")
        .order_by(Accessory.name, Accessory.id)
    ).unique().all()
    lots = db.scalars(
        select(AmmoLot)
        .options(
            joinedload(AmmoLot.ammo_product).joinedload(AmmoProduct.brand).joinedload(AmmoBrand.manufacturer),
            joinedload(AmmoLot.ammo_product).joinedload(AmmoProduct.caliber),
        )
        .where(AmmoLot.owner_id == user.id, AmmoLot.merged_into_lot_id.is_(None))
        .order_by(AmmoLot.created_at, AmmoLot.id)
    ).unique().all()
    balances = {lot.id: get_physical_inventory(db, lot_id=lot.id) for lot in lots}
    return templates.TemplateResponse(
        request=request,
        name="transfers/new.html",
        context=_context(
            request, user, firearms=firearms, accessories=accessories, ammo_lots=lots,
            ammo_balances=balances, csrf_token=csrf_token(request),
            prefill={key: request.query_params.get(key, "") for key in ("firearm_id", "accessory_id", "ammo_lot_id")},
        ),
    )


@router.get("/transfers/{transfer_id}")
def transfer_detail(
    transfer_id: UUID, request: Request,
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    transfer = db.scalar(
        select(InventoryTransfer)
        .options(joinedload(InventoryTransfer.sender), joinedload(InventoryTransfer.recipient),
                 selectinload(InventoryTransfer.items))
        .where(
            InventoryTransfer.id == transfer_id,
            or_(InventoryTransfer.sender_id == user.id, InventoryTransfer.recipient_id == user.id),
        )
    )
    if transfer is None:
        raise HTTPException(status_code=404, detail="Transfer request not found.")
    return templates.TemplateResponse(request=request, name="transfers/detail.html", context=_context(
        request, user, transfer=transfer, csrf_token=csrf_token(request),
    ))


@router.post("/api/transfers", status_code=201, dependencies=[Depends(require_csrf)])
def transfer_create(
    payload: TransferCreateBody,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        transfer = transfers.create_transfer(
            db, sender=user, recipient_identity=payload.recipient, message=payload.message,
            selections=[item.model_dump() for item in payload.items],
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"success": True, "transfer_id": str(transfer.id), "redirect_url": f"/transfers/{transfer.id}"}


def _respond(transfer_id: UUID, action: str, user: User, db: Session):
    try:
        transfer = transfers.respond_transfer(db, transfer_id=transfer_id, actor=user, action=action)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"success": True, "status": transfer.status, "redirect_url": f"/transfers/{transfer.id}"}


@router.post("/api/transfers/{transfer_id}/accept", dependencies=[Depends(require_csrf)])
def transfer_accept(transfer_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _respond(transfer_id, "accept", user, db)


@router.post("/api/transfers/{transfer_id}/reject", dependencies=[Depends(require_csrf)])
def transfer_reject(transfer_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _respond(transfer_id, "reject", user, db)


@router.post("/api/transfers/{transfer_id}/cancel", dependencies=[Depends(require_csrf)])
def transfer_cancel(transfer_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _respond(transfer_id, "cancel", user, db)
