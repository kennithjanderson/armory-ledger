from datetime import date
from decimal import Decimal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.dependencies import get_current_user, get_db
from app.models.firearm import (
    DatePrecision,
    Firearm,
    FirearmStatus,
    FirearmType,
)
from app.models.accessory import Accessory
from app.models.user import User
from app.main_templates import templates

from app.models.audit_event import AuditEvent
from app.models.inventory_transfer import InventoryTransfer, InventoryTransferItem

from app.models.caliber import Caliber

from app.models.organization import Organization, ManufacturerProfile

from app.services.manufacturer_service import (
    find_exact_manufacturer,
    find_similar_manufacturers,
    create_manufacturer,
)

from app.services.range_service import get_firearm_recorded_rounds
from app.services.accessory_service import get_compatible_accessories
from app.services.caliber_service import list_selectable_calibers
from app.services.shared_inventory_service import (
    accessible_shares,
    accessory_read_view,
    firearm_read_view,
    require_shared_read,
    shared_range_sessions,
)
from app.models.range_session import RangeSession
from app.models.range_session_firearm import RangeSessionFirearm
from app.models.range_session_ammo_usage import RangeSessionAmmoUsage


router = APIRouter(
    prefix="/firearms",
    tags=["firearms"],
)


def _has_completed_transfer_out(db: Session, firearm_id: UUID) -> bool:
    return db.scalar(
        select(InventoryTransferItem.id)
        .join(InventoryTransfer, InventoryTransfer.id == InventoryTransferItem.transfer_id)
        .where(
            InventoryTransferItem.source_firearm_id == firearm_id,
            InventoryTransfer.status == "accepted",
        )
        .limit(1)
    ) is not None

class ManufacturerCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class IncludedAccessoryRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    quantity: int = Field(default=1, ge=1, le=100000)
    manufacturer_id: UUID | None = None
    model: str | None = Field(default=None, max_length=255)
    serial_number: str | None = Field(default=None, max_length=255)

class FirearmCreateRequest(BaseModel):
    manufacturer_id: UUID | None = None
    model: str = Field(min_length=1, max_length=255)
    serial_number: str | None = Field(default=None, max_length=255)
    firearm_type: FirearmType
    caliber_id: UUID | None = None
    manufacture_date: date | None = None
    manufacture_date_precision: DatePrecision = DatePrecision.UNKNOWN
    obtained_date: date | None = None
    obtained_date_precision: DatePrecision = DatePrecision.UNKNOWN
    purchase_price: Decimal | None = Field(
        default=None, ge=0, max_digits=12, decimal_places=2,
        allow_inf_nan=False,
    )
    status: FirearmStatus = FirearmStatus.OWNED
    notes: str | None = None
    included_accessories: list[IncludedAccessoryRequest] = Field(
        default_factory=list, max_length=25
    )


class FirearmUpdateRequest(BaseModel):
    manufacturer_id: UUID | None = None
    model: str = Field(min_length=1, max_length=255)
    serial_number: str | None = Field(default=None, max_length=255)
    firearm_type: FirearmType
    caliber_id: UUID | None = None
    manufacture_date: date | None = None
    manufacture_date_precision: DatePrecision = DatePrecision.UNKNOWN
    obtained_date: date | None = None
    obtained_date_precision: DatePrecision = DatePrecision.UNKNOWN
    purchase_price: Decimal | None = Field(
        default=None, ge=0, max_digits=12, decimal_places=2,
        allow_inf_nan=False,
    )
    status: FirearmStatus
    notes: str | None = None
    included_accessories: list[IncludedAccessoryRequest] = Field(
        default_factory=list, max_length=25
    )


def _validated_included_accessories(db, items):
    cleaned = []
    seen = set()
    for item in items:
        name = " ".join(item.name.strip().split())
        if not name:
            raise ValueError("Included accessory name is required.")
        manufacturer_id = item.manufacturer_id
        if manufacturer_id is not None:
            manufacturer = db.scalar(
                select(Organization)
                .join(
                    ManufacturerProfile,
                    ManufacturerProfile.organization_id == Organization.id,
                )
                .where(
                    Organization.id == manufacturer_id,
                    ManufacturerProfile.is_selectable.is_(True),
                )
            )
            if manufacturer is None:
                raise ValueError("An included accessory manufacturer is invalid.")
        model = " ".join((item.model or "").strip().split()) or None
        serial_number = (item.serial_number or "").strip() or None
        identity = _included_accessory_identity(
            name, manufacturer_id, model, serial_number
        )
        if identity in seen:
            raise ValueError(
                "The same included accessory was entered more than once; use its quantity for multiples."
            )
        seen.add(identity)
        cleaned.append((name, item.quantity, manufacturer_id, model, serial_number))
    return cleaned


def _included_accessory_identity(name, manufacturer_id, model, serial_number):
    return (
        " ".join(name.split()).casefold(),
        manufacturer_id,
        " ".join((model or "").split()).casefold(),
        " ".join((serial_number or "").split()).casefold(),
    )

def validate_date_precision(
    value: date | None,
    precision: DatePrecision,
    field_name: str,
) -> None:
    if precision == DatePrecision.UNKNOWN:
        if value is not None:
            raise ValueError(
                f"{field_name} must be empty when precision is unknown."
            )
        return

    if value is None:
        raise ValueError(
            f"{field_name} is required when precision is not unknown."
        )

    if precision in {
        DatePrecision.YEAR,
        DatePrecision.APPROXIMATE_YEAR,
    }:
        if value.month != 1 or value.day != 1:
            raise ValueError(
                f"{field_name} must use January 1 for year-only precision."
            )

    if precision == DatePrecision.MONTH and value.day != 1:
        raise ValueError(
            f"{field_name} must use the first day of the month "
            "for month precision."
        )

@router.get("/")
async def firearm_list(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    firearms = db.scalars(
        select(Firearm)
        .options(joinedload(Firearm.manufacturer), joinedload(Firearm.caliber))
        .where(Firearm.owner_id == current_user.id)
        .order_by(Firearm.created_at.desc())
    ).all()

    shared_firearm_groups = []
    for owner, _access in accessible_shares(
        db, recipient_id=current_user.id, section="firearms"
    ):
        records = db.scalars(
            select(Firearm)
            .options(joinedload(Firearm.manufacturer), joinedload(Firearm.caliber))
            .where(Firearm.owner_id == owner.id)
            .order_by(Firearm.created_at.desc(), Firearm.id)
        ).all()
        if records:
            shared_firearm_groups.append({
                "owner": owner,
                "firearms": [firearm_read_view(record) for record in records],
            })

    return templates.TemplateResponse(
        request=request,
        name="firearms/list.html",
        context={
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "current_user": current_user,
            "is_admin": request.session["user"].get("is_admin", False),
            "firearms": firearms,
            "shared_firearm_groups": shared_firearm_groups,
        },
    )

@router.get("/new")
async def firearm_new(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    calibers = list_selectable_calibers(db)

    return templates.TemplateResponse(
        request=request,
        name="firearms/new.html",
        context={
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "current_user": current_user,
            "is_admin": request.session["user"].get("is_admin", False),
            "calibers": calibers,
            "firearm_types": list(FirearmType),
            "firearm_statuses": list(FirearmStatus),
            "date_precisions": list(DatePrecision),
        },
    )

@router.get("/manufacturer-search")
async def manufacturer_search(
    q: str = Query(default="", max_length=255),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    search_term = " ".join(q.strip().split())

    if not search_term:
        return {
            "query": "",
            "match_type": "empty",
            "exact": None,
            "similar": [],
        }

    exact = find_exact_manufacturer(db, search_term)

    if exact is not None:
        return {
            "query": search_term,
            "match_type": "exact",
            "exact": {
                "id": str(exact.id),
                "name": exact.name,
            },
            "similar": [],
        }

    similar = find_similar_manufacturers(
        db,
        search_term,
    )

    return {
        "query": search_term,
        "match_type": "similar" if similar else "none",
        "exact": None,
        "similar": [
            {
                "id": str(organization.id),
                "name": organization.name,
                "score": round(score, 3),
            }
            for organization, score in similar
        ],
    }

@router.post("/manufacturers", status_code=status.HTTP_201_CREATED)
async def manufacturer_create(
    payload: ManufacturerCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        manufacturer = create_manufacturer(
            db,
            payload.name,
        )
    except ValueError as exc:
        return {
            "success": False,
            "error": str(exc),
        }

    return {
        "success": True,
        "manufacturer": {
            "id": str(manufacturer.id),
            "name": manufacturer.name,
        },
    }

@router.post("/", status_code=status.HTTP_201_CREATED)
async def firearm_create(
    payload: FirearmCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    manufacturer = None

    if payload.manufacturer_id is not None:
        manufacturer = db.scalar(
            select(Organization)
            .join(
                ManufacturerProfile,
                ManufacturerProfile.organization_id == Organization.id,
            )
            .where(
                Organization.id == payload.manufacturer_id,
                ManufacturerProfile.is_selectable.is_(True),
            )
        )

        if manufacturer is None:
            return {
                "success": False,
                "error": "Selected manufacturer is invalid.",
            }

    caliber = None

    if payload.caliber_id is not None:
        caliber = db.scalar(
            select(Caliber).where(
                Caliber.id == payload.caliber_id,
                Caliber.is_selectable.is_(True),
            )
        )

        if caliber is None:
            return {
                "success": False,
                "error": "Selected caliber is invalid.",
            }

    model = " ".join(payload.model.strip().split())
    serial_number = (payload.serial_number or "").strip() or None

    if not model:
        return {
            "success": False,
            "error": "Model is required.",
        }

    try:
        validate_date_precision(
            payload.manufacture_date,
            payload.manufacture_date_precision,
            "Manufacture Date",
        )
        validate_date_precision(
            payload.obtained_date,
            payload.obtained_date_precision,
            "Obtained Date",
        )
    except ValueError as exc:
        return {
            "success": False,
            "error": str(exc),
        }

    notes = None
    if payload.notes is not None:
        notes = payload.notes.strip() or None

    try:
        included_accessories = _validated_included_accessories(
            db, payload.included_accessories
        )
    except ValueError as exc:
        return {"success": False, "error": str(exc)}

    firearm = Firearm(
        owner_id=current_user.id,
        manufacturer_id=manufacturer.id if manufacturer else None,
        caliber_id=caliber.id if caliber else None,
        model=model,
        serial_number=serial_number,
        firearm_type=payload.firearm_type,
        manufacture_date=payload.manufacture_date,
        manufacture_date_precision=payload.manufacture_date_precision,
        obtained_date=payload.obtained_date,
        obtained_date_precision=payload.obtained_date_precision,
        purchase_price=payload.purchase_price,
        purchase_currency="USD" if payload.purchase_price is not None else None,
        status=payload.status,
        notes=notes,
    )
    db.add(firearm)
    try:
        db.flush()
        for accessory_name, quantity, manufacturer_id, model, serial_number in included_accessories:
            db.add(Accessory(
                owner_id=current_user.id,
                name=accessory_name,
                quantity=quantity,
                manufacturer_id=manufacturer_id,
                model=model,
                serial_number=serial_number,
                included_with_firearm_id=firearm.id,
            ))
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(firearm)

    return {
        "success": True,
        "firearm": {
            "id": str(firearm.id),
        },
    }

@router.put("/{firearm_id}")
async def firearm_update(
    firearm_id: UUID,
    payload: FirearmUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    firearm = db.scalar(
        select(Firearm).where(
            Firearm.id == firearm_id,
            Firearm.owner_id == current_user.id,
        ).with_for_update()
    )

    if firearm is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Firearm not found.",
        )

    if firearm.status in {FirearmStatus.SOLD, FirearmStatus.TRANSFERRED} and _has_completed_transfer_out(db, firearm.id):
        return {"success": False, "error": "A firearm that has been transferred is read-only."}

    manufacturer = None

    if payload.manufacturer_id is not None:
        manufacturer = db.scalar(
            select(Organization)
            .join(
                ManufacturerProfile,
                ManufacturerProfile.organization_id == Organization.id,
            )
            .where(
                Organization.id == payload.manufacturer_id,
                ManufacturerProfile.is_selectable.is_(True),
            )
        )

        if manufacturer is None:
            return {
                "success": False,
                "error": "Selected manufacturer is invalid.",
            }

    caliber = None

    if payload.caliber_id is not None:
        caliber = db.scalar(
            select(Caliber).where(
                Caliber.id == payload.caliber_id,
                Caliber.is_selectable.is_(True),
            )
        )

        if caliber is None:
            return {
                "success": False,
                "error": "Selected caliber is invalid.",
            }

    model = " ".join(payload.model.strip().split())
    serial_number = (
        (payload.serial_number or "").strip() or None
        if "serial_number" in payload.model_fields_set
        else firearm.serial_number
    )

    if not model:
        return {
            "success": False,
            "error": "Model is required.",
        }

    try:
        validate_date_precision(
            payload.manufacture_date,
            payload.manufacture_date_precision,
            "Manufacture Date",
        )
        validate_date_precision(
            payload.obtained_date,
            payload.obtained_date_precision,
            "Obtained Date",
        )
    except ValueError as exc:
        return {
            "success": False,
            "error": str(exc),
        }

    notes = None
    if payload.notes is not None:
        notes = payload.notes.strip() or None

    try:
        included_accessories = _validated_included_accessories(
            db, payload.included_accessories
        )
    except ValueError as exc:
        return {"success": False, "error": str(exc)}

    existing_included = db.scalars(
            select(Accessory).where(
                Accessory.owner_id == current_user.id,
                Accessory.included_with_firearm_id == firearm.id,
            )
        ).all()
    existing_included_identities = {
        _included_accessory_identity(
            accessory.name,
            accessory.manufacturer_id,
            accessory.model,
            accessory.serial_number,
        )
        for accessory in existing_included
    }
    if any(
        _included_accessory_identity(name, manufacturer_id, model, serial_number)
        in existing_included_identities
        for name, _quantity, manufacturer_id, model, serial_number in included_accessories
    ):
        return {
            "success": False,
            "error": "That included accessory is already recorded for this firearm. Edit its quantity or details instead.",
        }

    changes = {}

    # Omitted fields preserve existing data; explicit null clears the price.
    price_supplied = "purchase_price" in payload.model_fields_set
    purchase_currency = firearm.purchase_currency
    if price_supplied:
        if firearm.purchase_currency not in (None, "USD"):
            raise HTTPException(
                status_code=422,
                detail="This form only supports purchase prices in USD.",
            )
        purchase_currency = (
            "USD" if payload.purchase_price is not None else None
        )
        if (
            firearm.purchase_price != payload.purchase_price
            or firearm.purchase_currency != purchase_currency
        ):
            changes["purchase_price"] = {
                "old": {
                    "amount": (
                        format(firearm.purchase_price, ".2f")
                        if firearm.purchase_price is not None else None
                    ),
                    "currency": firearm.purchase_currency,
                },
                "new": {
                    "amount": (
                        format(payload.purchase_price, ".2f")
                        if payload.purchase_price is not None else None
                    ),
                    "currency": purchase_currency,
                },
            }

    if firearm.manufacturer_id != payload.manufacturer_id:
        changes["manufacturer"] = {
            "old": {
                "id": str(firearm.manufacturer_id)
                if firearm.manufacturer_id
                else None,
                "name": firearm.manufacturer.name
                if firearm.manufacturer
                else None,
            },
            "new": {
                "id": str(manufacturer.id)
                if manufacturer
                else None,
                "name": manufacturer.name
                if manufacturer
                else None,
            },
        }

    if firearm.model != model:
        changes["model"] = {
            "old": firearm.model,
            "new": model,
        }

    if firearm.serial_number != serial_number:
        changes["serial_number"] = {
            "old": firearm.serial_number,
            "new": serial_number,
        }

    if firearm.firearm_type != payload.firearm_type:
        changes["firearm_type"] = {
            "old": firearm.firearm_type.value,
            "new": payload.firearm_type.value,
        }

    if firearm.caliber_id != payload.caliber_id:
        changes["caliber"] = {
            "old": {
                "id": str(firearm.caliber_id)
                if firearm.caliber_id
                else None,
                "name": firearm.caliber.name
                if firearm.caliber
                else None,
            },
            "new": {
                "id": str(caliber.id)
                if caliber
                else None,
                "name": caliber.name
                if caliber
                else None,
            },
        }

    if (
        firearm.manufacture_date != payload.manufacture_date
        or firearm.manufacture_date_precision
        != payload.manufacture_date_precision
    ):
        changes["manufacture_date"] = {
            "old": {
                "date": (
                    firearm.manufacture_date.isoformat()
                    if firearm.manufacture_date
                    else None
                ),
                "precision": firearm.manufacture_date_precision.value,
            },
            "new": {
                "date": (
                    payload.manufacture_date.isoformat()
                    if payload.manufacture_date
                    else None
                ),
                "precision": payload.manufacture_date_precision.value,
            },
        }

    if (
        firearm.obtained_date != payload.obtained_date
        or firearm.obtained_date_precision
        != payload.obtained_date_precision
    ):
        changes["obtained_date"] = {
            "old": {
                "date": (
                    firearm.obtained_date.isoformat()
                    if firearm.obtained_date
                    else None
                ),
                "precision": firearm.obtained_date_precision.value,
            },
            "new": {
                "date": (
                    payload.obtained_date.isoformat()
                    if payload.obtained_date
                    else None
                ),
                "precision": payload.obtained_date_precision.value,
            },
        }

    if firearm.status != payload.status:
        changes["status"] = {
            "old": firearm.status.value,
            "new": payload.status.value,
        }

    if firearm.notes != notes:
        changes["notes"] = {
            "old": firearm.notes,
            "new": notes,
        }

    if not changes and not included_accessories:
        return {
            "success": True,
            "changed": False,
            "firearm": {
                "id": str(firearm.id),
            },
        }

    firearm.manufacturer_id = (
        manufacturer.id if manufacturer else None
    )
    firearm.model = model
    firearm.serial_number = serial_number
    firearm.firearm_type = payload.firearm_type
    firearm.caliber_id = (
        caliber.id if caliber else None
    )

    firearm.manufacture_date = payload.manufacture_date
    firearm.manufacture_date_precision = (
        payload.manufacture_date_precision
    )
    firearm.obtained_date = payload.obtained_date
    firearm.obtained_date_precision = (
        payload.obtained_date_precision
    )
    if price_supplied:
        firearm.purchase_price = payload.purchase_price
        firearm.purchase_currency = purchase_currency
    firearm.status = payload.status
    firearm.notes = notes

    if changes:
        audit_event = AuditEvent(
            owner_id=firearm.owner_id,
            actor_user_id=current_user.id,
            entity_type="firearm",
            entity_id=firearm.id,
            action="updated",
            changes=changes,
        )
        db.add(audit_event)

    try:
        for accessory_name, quantity, manufacturer_id, model, serial_number in included_accessories:
            db.add(Accessory(
                owner_id=current_user.id,
                name=accessory_name,
                quantity=quantity,
                manufacturer_id=manufacturer_id,
                model=model,
                serial_number=serial_number,
                included_with_firearm_id=firearm.id,
            ))
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(firearm)

    return {
        "success": True,
        "changed": bool(changes),
        "accessories_added": len(included_accessories),
        "firearm": {
            "id": str(firearm.id),
        },
    }

@router.get("/{firearm_id}/edit")
async def firearm_edit(
    firearm_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    firearm = db.scalar(
        select(Firearm).where(
            Firearm.id == firearm_id,
            Firearm.owner_id == current_user.id,
        )
    )

    if firearm is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Firearm not found.",
        )

    if firearm.status in {FirearmStatus.SOLD, FirearmStatus.TRANSFERRED} and _has_completed_transfer_out(db, firearm.id):
        raise HTTPException(status_code=409, detail="A firearm that has been transferred is read-only.")

    calibers = list_selectable_calibers(db)
    included_accessories = db.scalars(
        select(Accessory).where(
            Accessory.owner_id == current_user.id,
            Accessory.included_with_firearm_id == firearm.id,
        ).order_by(Accessory.created_at, Accessory.id)
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="firearms/edit.html",
        context={
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "current_user": current_user,
            "is_admin": request.session["user"].get("is_admin", False),
            "firearm": firearm,
            "included_accessories": included_accessories,
            "calibers": calibers,
            "firearm_types": list(FirearmType),
            "firearm_statuses": list(FirearmStatus),
            "date_precisions": list(DatePrecision),
        },
    )

@router.get("/{firearm_id}")
async def firearm_detail(
    firearm_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    firearm = db.scalar(
        select(Firearm).where(
            Firearm.id == firearm_id,
            Firearm.owner_id == current_user.id,
        )
    )


    if firearm is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Firearm not found.",
        )

    transfer_locked = (
        firearm.status in {FirearmStatus.SOLD, FirearmStatus.TRANSFERRED}
        and _has_completed_transfer_out(db, firearm.id)
    )

    range_history = db.execute(
        select(
            RangeSession.id.label("session_id"),
            RangeSession.occurred_date,
            RangeSession.location,
            RangeSession.activity_type,
            func.coalesce(
                func.sum(RangeSessionAmmoUsage.quantity),
                0,
            ).label("rounds_fired"),
        )
        .join(
            RangeSessionFirearm,
            RangeSessionFirearm.range_session_id == RangeSession.id,
        )
        .outerjoin(
            RangeSessionAmmoUsage,
            RangeSessionAmmoUsage.range_session_firearm_id
            == RangeSessionFirearm.id,
        )
        .where(
            RangeSession.owner_id == current_user.id,
            RangeSessionFirearm.firearm_id == firearm.id,
        )
        .group_by(
            RangeSession.id,
            RangeSession.occurred_date,
            RangeSession.location,
            RangeSession.activity_type,
        )
        .order_by(
            RangeSession.occurred_date.desc(),
            RangeSession.created_at.desc(),
        )
    ).all()

    linked_accessories = db.scalars(
        select(Accessory)
        .options(joinedload(Accessory.manufacturer))
        .where(
            Accessory.owner_id == current_user.id,
            or_(
                Accessory.included_with_firearm_id == firearm.id,
                Accessory.firearm_id == firearm.id,
            ),
        )
        .order_by(Accessory.name.asc(), Accessory.id)
    ).all()
    compatible_accessories = get_compatible_accessories(
        db, owner_id=current_user.id, firearm_id=firearm.id,
    )

    transfer_history_rows = db.execute(
        select(InventoryTransferItem, InventoryTransfer)
        .join(InventoryTransfer, InventoryTransfer.id == InventoryTransferItem.transfer_id)
        .where(
            InventoryTransferItem.item_type == "firearm",
            InventoryTransfer.status == "accepted",
            or_(
                (InventoryTransferItem.source_firearm_id == firearm.id)
                & (InventoryTransfer.sender_id == current_user.id),
                (InventoryTransferItem.recipient_firearm_id == firearm.id)
                & (InventoryTransfer.recipient_id == current_user.id),
            ),
        )
        .order_by(
            InventoryTransfer.completed_at.asc(),
            InventoryTransferItem.created_at.asc(),
            InventoryTransferItem.id.asc(),
        )
    ).all()
    firearm_transfer_history = []
    for item, transfer in transfer_history_rows:
        outgoing = item.source_firearm_id == firearm.id
        counterpart = transfer.recipient if outgoing else transfer.sender
        firearm_transfer_history.append({
            "direction": "out" if outgoing else "in",
            "counterpart_name": counterpart.display_name if counterpart else "Account unavailable",
            "completed_at": transfer.completed_at,
            "total_price": item.total_price,
            "currency": item.price_currency,
            "given": item.total_price == 0,
            "transfer_id": transfer.id,
        })

    return templates.TemplateResponse(
        request=request,
        name="firearms/detail.html",
        context={
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "current_user": current_user,
            "is_admin": request.session["user"].get("is_admin", False),
            "firearm": firearm,
            "transfer_locked": transfer_locked,
            "linked_accessories": linked_accessories,
            "compatible_accessories": compatible_accessories,
            "compatible_accessory_item_count": sum(
                accessory.quantity for accessory in compatible_accessories
            ),
            "firearm_transfer_history": firearm_transfer_history,
            "range_history": range_history,
            "recorded_rounds": get_firearm_recorded_rounds(
                db, owner_id=current_user.id, firearm_id=firearm.id,
            ),
        },
    )


@router.get("/shared/{owner_id}/{firearm_id}")
async def shared_firearm_detail(
    owner_id: UUID,
    firearm_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        owner = require_shared_read(
            db, owner_id=owner_id, actor_id=current_user.id, section="firearms"
        )
    except LookupError:
        raise HTTPException(status_code=404, detail="Firearm not found.")
    firearm = db.scalar(
        select(Firearm)
        .options(joinedload(Firearm.manufacturer), joinedload(Firearm.caliber))
        .where(Firearm.id == firearm_id, Firearm.owner_id == owner.id)
    )
    if firearm is None:
        raise HTTPException(status_code=404, detail="Firearm not found.")
    can_view_accessories = any(
        _share_owner.id == owner.id
        for _share_owner, _access in accessible_shares(
            db, recipient_id=current_user.id, section="accessories"
        )
    )
    compatible_accessories = []
    if can_view_accessories:
        compatible_accessories = [
            accessory_read_view(record, owner_id=owner.id)
            for record in get_compatible_accessories(
                db, owner_id=owner.id, firearm_id=firearm.id,
            )
        ]
    can_view_log = any(
        _share_owner.id == owner.id
        for _share_owner, _access in accessible_shares(
            db, recipient_id=current_user.id, section="shooting_log"
        )
    )
    recorded_rounds = None
    if can_view_log:
        recorded_rounds = sum(
            record["rounds"]
            for view in shared_range_sessions(db, owner_id=owner.id)
            for record in view["firearm_records"]
            if record["firearm"].id == firearm.id
        ) + firearm.inherited_rounds_fired
    return templates.TemplateResponse(
        request=request,
        name="shared/firearm_detail.html",
        context={
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "current_user": current_user,
            "is_admin": request.session["user"].get("is_admin", False),
            "owner": owner,
            "firearm": firearm_read_view(firearm),
            "recorded_rounds": recorded_rounds,
            "can_view_accessories": can_view_accessories,
            "compatible_accessories": compatible_accessories,
            "compatible_accessory_item_count": sum(
                accessory.quantity for accessory in compatible_accessories
            ),
        },
    )
