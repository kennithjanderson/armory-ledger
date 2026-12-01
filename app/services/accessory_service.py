from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.accessory import Accessory
from app.models.accessory_firearm_compatibility import accessory_firearm_compatibilities
from app.models.audit_event import AuditEvent
from app.models.firearm import Firearm
from app.models.organization import Organization


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None

    value = value.strip()
    return value or None


def _validate_location(
    *,
    firearm_id: UUID | None,
    storage_location: str | None,
) -> None:
    if firearm_id is not None and storage_location is not None:
        raise ValueError(
            "An accessory cannot be assigned to a firearm "
            "and a storage location at the same time."
        )


def _get_owned_firearm(
    db: Session,
    *,
    owner_id: UUID,
    firearm_id: UUID,
) -> Firearm:
    firearm = db.scalar(
        select(Firearm).where(
            Firearm.id == firearm_id,
            Firearm.owner_id == owner_id,
        )
    )

    if firearm is None:
        raise LookupError("Firearm not found.")

    return firearm


def _get_owned_firearms(
    db: Session,
    *,
    owner_id: UUID,
    firearm_ids: list[UUID] | set[UUID] | None,
) -> list[Firearm]:
    requested_ids = set(firearm_ids or [])
    if not requested_ids:
        return []

    firearms = db.scalars(
        select(Firearm)
        .options(joinedload(Firearm.manufacturer), joinedload(Firearm.caliber))
        .where(Firearm.owner_id == owner_id, Firearm.id.in_(requested_ids))
        .order_by(Firearm.model, Firearm.id)
    ).all()
    if len(firearms) != len(requested_ids):
        raise LookupError("One or more compatible firearms were not found.")
    return firearms


def get_accessory(
    db: Session,
    *,
    owner_id: UUID,
    accessory_id: UUID,
) -> Accessory:
    accessory = db.scalar(
        select(Accessory)
        .options(
            joinedload(Accessory.manufacturer),
            joinedload(Accessory.firearm),
            joinedload(Accessory.included_with_firearm),
            selectinload(Accessory.compatible_firearms),
        )
        .where(
            Accessory.id == accessory_id,
            Accessory.owner_id == owner_id,
        )
    )

    if accessory is None:
        raise LookupError("Accessory not found.")

    return accessory


def create_accessory(
    db: Session,
    *,
    owner_id: UUID,
    name: str,
    quantity: int = 1,
    manufacturer_id: UUID | None = None,
    model: str | None = None,
    serial_number: str | None = None,
    purchase_price: Decimal | None = None,
    purchase_currency: str | None = None,
    purchase_date: date | None = None,
    purchase_location: str | None = None,
    firearm_id: UUID | None = None,
    included_with_firearm_id: UUID | None = None,
    compatible_firearm_ids: list[UUID] | None = None,
    storage_location: str | None = None,
    notes: str | None = None,
) -> Accessory:
    name = name.strip()

    if not name:
        raise ValueError("Accessory name is required.")

    if quantity < 1:
        raise ValueError("Accessory quantity must be at least 1.")

    model = _clean_optional(model)
    serial_number = _clean_optional(serial_number)
    purchase_location = _clean_optional(purchase_location)
    storage_location = _clean_optional(storage_location)
    notes = _clean_optional(notes)
    if purchase_price is not None and purchase_price < 0:
        raise ValueError("Purchase price cannot be negative.")
    if purchase_price is None:
        purchase_currency = None
    elif purchase_currency != "USD":
        raise ValueError("Purchase price currency must be USD.")

    _validate_location(
        firearm_id=firearm_id,
        storage_location=storage_location,
    )

    if manufacturer_id is not None:
        manufacturer = db.get(Organization, manufacturer_id)

        if manufacturer is None:
            raise LookupError("Manufacturer not found.")

    if firearm_id is not None:
        _get_owned_firearm(
            db,
            owner_id=owner_id,
            firearm_id=firearm_id,
        )

    if included_with_firearm_id is not None:
        _get_owned_firearm(
            db,
            owner_id=owner_id,
            firearm_id=included_with_firearm_id,
        )

    compatible_firearms = _get_owned_firearms(
        db, owner_id=owner_id, firearm_ids=compatible_firearm_ids,
    )

    accessory = Accessory(
        owner_id=owner_id,
        name=name,
        quantity=quantity,
        manufacturer_id=manufacturer_id,
        model=model,
        serial_number=serial_number,
        purchase_price=purchase_price,
        purchase_currency=purchase_currency,
        purchase_date=purchase_date,
        purchase_location=purchase_location,
        firearm_id=firearm_id,
        included_with_firearm_id=included_with_firearm_id,
        compatible_firearms=compatible_firearms,
        storage_location=storage_location,
        notes=notes,
    )

    db.add(accessory)

    try:
        db.commit()
        db.refresh(accessory)
    except Exception:
        db.rollback()
        raise

    return accessory

def update_accessory(
    db: Session,
    *,
    owner_id: UUID,
    actor_user_id: UUID,
    accessory_id: UUID,
    name: str,
    quantity: int = 1,
    manufacturer_id: UUID | None = None,
    model: str | None = None,
    serial_number: str | None = None,
    purchase_price: Decimal | None = None,
    purchase_currency: str | None = None,
    purchase_date: date | None = None,
    purchase_location: str | None = None,
    firearm_id: UUID | None = None,
    included_with_firearm_id: UUID | None = None,
    compatible_firearm_ids: list[UUID] | None = None,
    storage_location: str | None = None,
    notes: str | None = None,
) -> Accessory:
    accessory = get_accessory(
        db,
        owner_id=owner_id,
        accessory_id=accessory_id,
    )
    accessory = db.scalar(
        select(Accessory).where(
            Accessory.id == accessory_id,
            Accessory.owner_id == owner_id,
        ).with_for_update()
    )
    if accessory is None:
        raise LookupError("Accessory not found.")
    if accessory.ownership_status != "owned":
        raise ValueError("Sold or given accessories cannot be edited.")

    name = name.strip()

    if not name:
        raise ValueError("Accessory name is required.")

    if quantity < 1:
        raise ValueError("Accessory quantity must be at least 1.")

    model = _clean_optional(model)
    serial_number = _clean_optional(serial_number)
    purchase_location = _clean_optional(purchase_location)
    storage_location = _clean_optional(storage_location)
    notes = _clean_optional(notes)
    if purchase_price is not None and purchase_price < 0:
        raise ValueError("Purchase price cannot be negative.")
    if purchase_price is None:
        purchase_currency = None
    elif purchase_currency != "USD":
        raise ValueError("Purchase price currency must be USD.")

    _validate_location(
        firearm_id=firearm_id,
        storage_location=storage_location,
    )

    if manufacturer_id is not None:
        manufacturer = db.get(Organization, manufacturer_id)

        if manufacturer is None:
            raise LookupError("Manufacturer not found.")

    if firearm_id is not None:
        _get_owned_firearm(
            db,
            owner_id=owner_id,
            firearm_id=firearm_id,
        )

    if included_with_firearm_id is not None:
        _get_owned_firearm(
            db,
            owner_id=owner_id,
            firearm_id=included_with_firearm_id,
        )

    compatible_firearms = _get_owned_firearms(
        db, owner_id=owner_id, firearm_ids=compatible_firearm_ids,
    )
    previous_compatible_ids = sorted(
        str(firearm.id)
        for firearm in accessory.compatible_firearms
        if firearm.owner_id == owner_id
    )
    new_compatible_ids = sorted(str(firearm.id) for firearm in compatible_firearms)

    changes = {}

    fields = {
        "name": name,
        "quantity": quantity,
        "manufacturer_id": manufacturer_id,
        "model": model,
        "serial_number": serial_number,
        "purchase_price": purchase_price,
        "purchase_currency": purchase_currency,
        "purchase_date": purchase_date,
        "purchase_location": purchase_location,
        "firearm_id": firearm_id,
        "included_with_firearm_id": included_with_firearm_id,
        "storage_location": storage_location,
        "notes": notes,
    }

    for field_name, new_value in fields.items():
        old_value = getattr(accessory, field_name)

        if old_value != new_value:
            changes[field_name] = {
                "old": (
                    str(old_value)
                    if old_value is not None
                    else None
                ),
                "new": (
                    str(new_value)
                    if new_value is not None
                    else None
                ),
            }

            setattr(accessory, field_name, new_value)

    if previous_compatible_ids != new_compatible_ids:
        changes["compatible_firearm_ids"] = {
            "old": previous_compatible_ids,
            "new": new_compatible_ids,
        }
        accessory.compatible_firearms = compatible_firearms

    if not changes:
        return accessory

    audit_event = AuditEvent(
        owner_id=owner_id,
        actor_user_id=actor_user_id,
        entity_type="accessory",
        entity_id=accessory.id,
        action="updated",
        changes=changes,
    )

    db.add(audit_event)

    try:
        db.commit()
        db.refresh(accessory)
    except Exception:
        db.rollback()
        raise

    return accessory


def get_compatible_firearms(
    db: Session,
    *,
    owner_id: UUID,
    accessory_id: UUID,
) -> list[Firearm]:
    """Return only firearms belonging to the accessory's owner."""
    return db.scalars(
        select(Firearm)
        .join(
            accessory_firearm_compatibilities,
            accessory_firearm_compatibilities.c.firearm_id == Firearm.id,
        )
        .join(
            Accessory,
            accessory_firearm_compatibilities.c.accessory_id == Accessory.id,
        )
        .options(joinedload(Firearm.manufacturer), joinedload(Firearm.caliber))
        .where(
            accessory_firearm_compatibilities.c.accessory_id == accessory_id,
            Accessory.owner_id == owner_id,
            Firearm.owner_id == owner_id,
        )
        .order_by(Firearm.model, Firearm.id)
    ).all()


def get_compatible_accessories(
    db: Session,
    *,
    owner_id: UUID,
    firearm_id: UUID,
) -> list[Accessory]:
    """Return only currently owned accessory records belonging to the owner."""
    return db.scalars(
        select(Accessory)
        .join(
            accessory_firearm_compatibilities,
            accessory_firearm_compatibilities.c.accessory_id == Accessory.id,
        )
        .join(
            Firearm,
            accessory_firearm_compatibilities.c.firearm_id == Firearm.id,
        )
        .options(joinedload(Accessory.manufacturer))
        .where(
            accessory_firearm_compatibilities.c.firearm_id == firearm_id,
            Accessory.owner_id == owner_id,
            Firearm.owner_id == owner_id,
            Accessory.ownership_status == "owned",
        )
        .order_by(Accessory.name, Accessory.model, Accessory.id)
    ).all()
