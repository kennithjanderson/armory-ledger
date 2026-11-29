"""Owner-scoped, recipient-accepted inventory transfer operations."""
from datetime import date, datetime, time, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.accessory import Accessory
from app.models.ammo_inventory_transaction import AmmoInventoryTransaction, AmmoTransactionType
from app.models.ammo_lot import AmmoLot
from app.models.audit_event import AuditEvent
from app.models.firearm import DatePrecision, Firearm, FirearmStatus, FirearmType
from app.models.inventory_transfer import (
    InventoryTransfer,
    InventoryTransferAuditEvent,
    InventoryTransferItem,
)
from app.models.notification import NotificationEvent, NotificationRecipient
from app.models.organization import Organization
from app.models.caliber import Caliber
from app.models.user import User
from app.services.ammo_inventory_service import (
    get_physical_inventory,
    lock_owned_lots,
    queue_inventory_transition,
)
from app.services.notification_service import mail_config, utcnow
from app.services.range_service import get_firearm_recorded_rounds


def _money(value) -> Decimal:
    try:
        result = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except Exception as exc:
        raise ValueError("Enter a valid USD price for every transfer item.") from exc
    if not result.is_finite() or result < 0 or result > Decimal("9999999999.99"):
        raise ValueError("Transfer prices must be between $0.00 and $9,999,999,999.99.")
    return result


def _recipient(db: Session, *, sender_id: UUID, identity: str) -> User:
    value = " ".join(identity.strip().split()) if isinstance(identity, str) else ""
    if not value:
        raise ValueError("Enter the recipient's email address or display name.")
    if "@" in value:
        rows = db.scalars(select(User).where(func.lower(func.trim(User.email)) == value.casefold()).limit(2)).all()
    else:
        rows = db.scalars(select(User).where(func.lower(func.trim(User.display_name)) == value.casefold()).limit(2)).all()
    if not rows:
        raise LookupError("The recipient must already have an Armory Ledger account. Check the email or display name.")
    if len(rows) != 1:
        raise ValueError("More than one account matches that display name. Enter the recipient's email address.")
    if rows[0].id == sender_id:
        raise ValueError("You cannot transfer inventory to your own account.")
    return rows[0]


def _audit(db: Session, transfer: InventoryTransfer, actor_id: UUID, action: str, details: dict) -> None:
    db.add(InventoryTransferAuditEvent(
        transfer_id=transfer.id, actor_user_id=actor_id, action=action, details=details,
    ))


def _notify(db: Session, *, user: User, event_key: str, title: str, message: str, action: str) -> None:
    if db.scalar(select(NotificationEvent.id).where(NotificationEvent.event_key == event_key)):
        return
    event = NotificationEvent(
        event_key=event_key, kind="inventory_transfer", scope="user", severity="info",
        title=title, message=message, action=action, updated_at=utcnow(),
    )
    db.add(event)
    db.flush()
    email_enabled = mail_config(db)["enabled"]
    email_state = "pending" if email_enabled and user.email else "disabled"
    diagnostic = None
    if email_enabled and not user.email:
        email_state = "failed"
        diagnostic = "Account has no email; update identity-provider claims"
    db.add(NotificationRecipient(
        event_id=event.id, user_id=user.id, in_app=True,
        email_state=email_state, diagnostic=diagnostic,
    ))


def _firearm_snapshot(db: Session, firearm: Firearm, *, include_notes: bool) -> dict:
    manufacturer = db.get(Organization, firearm.manufacturer_id) if firearm.manufacturer_id else None
    caliber = db.get(Caliber, firearm.caliber_id) if firearm.caliber_id else None
    return {
        "manufacturer_id": str(firearm.manufacturer_id) if firearm.manufacturer_id else None,
        "manufacturer": manufacturer.name if manufacturer else None,
        "model": firearm.model,
        "serial_number": firearm.serial_number,
        "firearm_type": firearm.firearm_type.value,
        "caliber_id": str(firearm.caliber_id) if firearm.caliber_id else None,
        "caliber": caliber.name if caliber else None,
        "manufacture_date": firearm.manufacture_date.isoformat() if firearm.manufacture_date else None,
        "manufacture_date_precision": firearm.manufacture_date_precision.value,
        "rounds_fired": get_firearm_recorded_rounds(db, owner_id=firearm.owner_id, firearm_id=firearm.id),
        "source_updated_at": firearm.updated_at.isoformat() if firearm.updated_at else None,
        "source_notes": firearm.notes if include_notes else None,
    }


def _accessory_snapshot(db: Session, accessory: Accessory, *, include_notes: bool) -> dict:
    manufacturer = db.get(Organization, accessory.manufacturer_id) if accessory.manufacturer_id else None
    return {
        "manufacturer_id": str(accessory.manufacturer_id) if accessory.manufacturer_id else None,
        "manufacturer": manufacturer.name if manufacturer else None,
        "name": accessory.name,
        "quantity": accessory.quantity,
        "model": accessory.model,
        "serial_number": accessory.serial_number,
        "source_updated_at": accessory.updated_at.isoformat() if accessory.updated_at else None,
        "source_notes": accessory.notes if include_notes else None,
    }


def _ammo_snapshot(lot: AmmoLot, *, include_notes: bool) -> dict:
    product = lot.ammo_product
    return {
        "ammo_product_id": str(product.id),
        "manufacturer": product.brand.manufacturer.name,
        "caliber": product.caliber.name,
        "ammunition_type": product.ammunition_type,
        "grain_weight": str(product.grain_weight) if product.grain_weight is not None else None,
        "projectile_type": product.projectile_type,
        "shell_length_inches": str(product.shell_length_inches) if product.shell_length_inches is not None else None,
        "shot_size": product.shot_size,
        "shot_type": product.shot_type,
        "product_name": product.product_name,
        "manufacturer_sku": product.manufacturer_sku,
        "lot_number": lot.lot_number,
        "source_notes": lot.notes if include_notes else None,
    }


def _line_total(*, item_type: str, quantity: int, mode: str, entered: Decimal) -> Decimal:
    amount = _money(entered)
    if item_type != "ammunition" and mode != "total":
        raise ValueError("Firearms and accessories use a total price per record.")
    if item_type == "ammunition" and mode not in {"total", "per_round"}:
        raise ValueError("Choose total price or price per round for ammunition.")
    total = amount if mode == "total" else amount * quantity
    return _money(total)


def create_transfer(
    db: Session,
    *,
    sender: User,
    recipient_identity: str,
    message: str | None,
    selections: list[dict],
) -> InventoryTransfer:
    if not selections or len(selections) > 50:
        raise ValueError("Select between 1 and 50 inventory records for a transfer.")
    recipient = _recipient(db, sender_id=sender.id, identity=recipient_identity)
    cleaned_message = message.strip() if message else None
    if cleaned_message and len(cleaned_message) > 2000:
        raise ValueError("Transfer message must be 2,000 characters or fewer.")

    seen = set()
    transfer = InventoryTransfer(
        sender_id=sender.id, recipient_id=recipient.id, status="pending", message=cleaned_message,
    )
    source_details = []
    try:
        db.add(transfer)
        db.flush()
        # Lock and validate selected source records in stable type/UUID order.
        for selection in sorted(selections, key=lambda item: (item["item_type"], str(item["record_id"]))):
            item_type = selection["item_type"]
            record_id = UUID(str(selection["record_id"]))
            identity = (item_type, record_id)
            if identity in seen:
                raise ValueError("The same inventory record was selected more than once.")
            seen.add(identity)
            quantity = int(selection.get("quantity", 1))
            mode = selection.get("price_mode", "total")
            entered = _money(selection.get("price_value", "0.00"))
            total = _line_total(item_type=item_type, quantity=quantity, mode=mode, entered=entered)
            include_notes = bool(selection.get("include_notes", False))
            source_id_fields = {
                "firearm": "source_firearm_id",
                "accessory": "source_accessory_id",
                "ammunition": "source_ammo_lot_id",
            }
            if item_type not in source_id_fields:
                raise ValueError("Unknown transfer item type.")

            snapshot = None
            source_fields = {name: None for name in source_id_fields.values()}
            if item_type == "firearm":
                source = db.scalar(select(Firearm).where(
                    Firearm.id == record_id, Firearm.owner_id == sender.id,
                ).with_for_update())
                if source is None:
                    raise LookupError("A selected firearm is not in your inventory.")
                if source.status != FirearmStatus.OWNED or quantity != 1:
                    raise ValueError("Only currently owned firearms can be transferred.")
                snapshot = _firearm_snapshot(db, source, include_notes=include_notes)
                source_fields["source_firearm_id"] = source.id
            elif item_type == "accessory":
                source = db.scalar(select(Accessory).where(
                    Accessory.id == record_id, Accessory.owner_id == sender.id,
                ).with_for_update())
                if source is None:
                    raise LookupError("A selected accessory is not in your inventory.")
                if source.ownership_status != "owned" or quantity < 1 or quantity > source.quantity:
                    raise ValueError("Transfer quantity exceeds the currently owned accessory quantity.")
                snapshot = _accessory_snapshot(db, source, include_notes=include_notes)
                source_fields["source_accessory_id"] = source.id
            else:
                lot = db.scalar(select(AmmoLot).where(
                    AmmoLot.id == record_id, AmmoLot.owner_id == sender.id,
                ).with_for_update())
                if lot is None:
                    raise LookupError("A selected ammunition lot is not in your inventory.")
                if lot.is_merged:
                    raise ValueError("Merged ammunition lots cannot be transferred.")
                if quantity < 1 or quantity > get_physical_inventory(db, lot_id=lot.id):
                    raise ValueError("Transfer quantity exceeds rounds currently on hand.")
                snapshot = _ammo_snapshot(lot, include_notes=include_notes)
                source_fields["source_ammo_lot_id"] = lot.id

            db.add(InventoryTransferItem(
                transfer_id=transfer.id,
                item_type=item_type,
                **source_fields,
                quantity=quantity,
                price_mode=mode,
                entered_price=entered,
                total_price=total,
                price_currency="USD",
                item_snapshot=snapshot,
            ))
            source_details.append({"item_type": item_type, "source_record_id": str(record_id), "quantity": quantity})

        db.flush()
        _audit(db, transfer, sender.id, "created", {"recipient_id": str(recipient.id), "items": source_details})
        _notify(
            db, user=recipient, event_key=f"inventory-transfer:{transfer.id}:pending:{recipient.id}",
            title="Inventory transfer received",
            message=f"{sender.display_name} sent you an inventory transfer to review.",
            action=f"/transfers/{transfer.id}",
        )
        db.commit()
        db.refresh(transfer)
        return transfer
    except Exception:
        db.rollback()
        raise


def _item_sources(db: Session, item: InventoryTransferItem, transfer: InventoryTransfer):
    if item.item_type == "firearm":
        source = db.scalar(select(Firearm).where(
            Firearm.id == item.source_firearm_id,
            Firearm.owner_id == transfer.sender_id,
        ).with_for_update())
        if source is None or source.status != FirearmStatus.OWNED:
            raise ValueError("A firearm in this request is no longer available. No items were transferred.")
        if source.updated_at and item.item_snapshot.get("source_updated_at") != source.updated_at.isoformat():
            raise ValueError("A firearm changed after this request was sent. Cancel it and create a new request.")
        current_rounds = get_firearm_recorded_rounds(db, owner_id=transfer.sender_id, firearm_id=source.id)
        if current_rounds != item.item_snapshot.get("rounds_fired"):
            raise ValueError("A firearm's recorded round count changed after this request. Cancel and resend it.")
        return source
    if item.item_type == "accessory":
        source = db.scalar(select(Accessory).where(
            Accessory.id == item.source_accessory_id,
            Accessory.owner_id == transfer.sender_id,
        ).with_for_update())
        if (
            source is None
            or source.ownership_status != "owned"
            or source.quantity != item.item_snapshot.get("quantity")
            or item.quantity > source.quantity
        ):
            raise ValueError("An accessory in this request is no longer available. No items were transferred.")
        if source.updated_at and item.item_snapshot.get("source_updated_at") != source.updated_at.isoformat():
            raise ValueError("An accessory changed after this request was sent. Cancel it and create a new request.")
        return source
    lot = db.scalar(select(AmmoLot).where(
        AmmoLot.id == item.source_ammo_lot_id,
        AmmoLot.owner_id == transfer.sender_id,
    ).with_for_update())
    if lot is None or lot.is_merged:
        raise ValueError("An ammunition lot in this request is no longer available. No items were transferred.")
    if get_physical_inventory(db, lot_id=lot.id) < item.quantity:
        raise ValueError("An ammunition lot no longer has the requested quantity. No items were transferred.")
    return lot


def _combined_notes(snapshot: dict, message: str | None) -> str | None:
    notes = snapshot.get("source_notes")
    pieces = [value.strip() for value in (notes, message) if value and value.strip()]
    return "\n\n".join(pieces) or None


def _prior_firearm_record_for_return(
    db: Session, *, source_firearm: Firearm, recipient: User,
) -> Firearm | None:
    """Find this firearm's exact prior record for the accepting owner.

    Transfer item UUID links form the lineage. Names, serial numbers and other
    user-editable attributes are deliberately not used to match records.
    """
    firearm_id = source_firearm.id
    visited: set[UUID] = set()
    while firearm_id not in visited:
        visited.add(firearm_id)
        prior = db.execute(
            select(InventoryTransferItem, InventoryTransfer)
            .join(InventoryTransfer, InventoryTransfer.id == InventoryTransferItem.transfer_id)
            .where(
                InventoryTransferItem.item_type == "firearm",
                InventoryTransferItem.recipient_firearm_id == firearm_id,
                InventoryTransfer.status == "accepted",
            )
            .order_by(
                InventoryTransfer.completed_at.desc(),
                InventoryTransferItem.created_at.desc(),
                InventoryTransferItem.id.desc(),
            )
            .limit(1)
        ).first()
        if prior is None:
            return None

        prior_item, prior_transfer = prior
        prior_source_id = prior_item.source_firearm_id
        if prior_source_id is None:
            return None
        if prior_transfer.sender_id == recipient.id:
            candidate = db.scalar(
                select(Firearm)
                .where(
                    Firearm.id == prior_source_id,
                    Firearm.owner_id == recipient.id,
                )
                .with_for_update()
            )
            if candidate and candidate.status in {
                FirearmStatus.SOLD, FirearmStatus.TRANSFERRED,
            }:
                return candidate
            return None
        firearm_id = prior_source_id
    return None


def _reactivate_firearm(
    db: Session, *, target: Firearm, source: Firearm, snapshot: dict,
    item: InventoryTransferItem, transfer: InventoryTransfer,
    accepted_date: date,
) -> dict:
    """Restore a returned firearm's prior UUID and append current ownership."""
    old_values = {
        "status": target.status.value,
        "obtained_date": target.obtained_date.isoformat() if target.obtained_date else None,
        "purchase_price": str(target.purchase_price) if target.purchase_price is not None else None,
        "inherited_rounds_fired": target.inherited_rounds_fired,
    }
    local_rounds = get_firearm_recorded_rounds(
        db, owner_id=target.owner_id, firearm_id=target.id,
    ) - target.inherited_rounds_fired
    if local_rounds < 0:
        raise ValueError("The firearm's recorded round history is inconsistent; no items were transferred.")
    source_rounds = get_firearm_recorded_rounds(
        db, owner_id=source.owner_id, firearm_id=source.id,
    )
    # The two records may already represent overlapping lifetime history from
    # earlier transfers. Keep the greater total instead of adding snapshots a
    # second time. New source-account range use is reflected when it is larger.
    target.inherited_rounds_fired = max(
        target.inherited_rounds_fired,
        source_rounds - local_rounds,
        0,
    )

    target.manufacturer_id = UUID(snapshot["manufacturer_id"]) if snapshot.get("manufacturer_id") else None
    target.caliber_id = UUID(snapshot["caliber_id"]) if snapshot.get("caliber_id") else None
    target.model = snapshot["model"]
    target.serial_number = snapshot.get("serial_number")
    target.firearm_type = FirearmType(snapshot["firearm_type"])
    target.manufacture_date = (
        date.fromisoformat(snapshot["manufacture_date"])
        if snapshot.get("manufacture_date") else None
    )
    target.manufacture_date_precision = DatePrecision(snapshot["manufacture_date_precision"])
    target.obtained_date = accepted_date
    target.obtained_date_precision = DatePrecision.EXACT
    target.purchase_price = item.total_price
    target.purchase_currency = item.price_currency
    target.status = FirearmStatus.OWNED
    incoming_notes = _combined_notes(snapshot, transfer.message)
    if incoming_notes:
        existing_notes = target.notes.strip() if target.notes else ""
        if incoming_notes not in existing_notes:
            target.notes = "\n\n".join(value for value in (existing_notes, incoming_notes) if value) or None
    db.flush()
    return {
        "previous": old_values,
        "rounds_fired": source_rounds,
    }


def accept_transfer(db: Session, *, transfer_id: UUID, recipient: User) -> InventoryTransfer:
    transfer = db.scalar(select(InventoryTransfer).where(
        InventoryTransfer.id == transfer_id, InventoryTransfer.recipient_id == recipient.id,
    ).with_for_update())
    if transfer is None:
        raise LookupError("Transfer request not found.")
    if transfer.status != "pending":
        raise ValueError("This transfer request is no longer pending.")
    sender = db.get(User, transfer.sender_id)
    if sender is None:
        raise ValueError("The sending account is no longer available.")
    items = db.scalars(select(InventoryTransferItem).where(
        InventoryTransferItem.transfer_id == transfer.id,
    ).order_by(InventoryTransferItem.item_type, InventoryTransferItem.id).with_for_update()).all()
    try:
        source_by_item = {item.id: _item_sources(db, item, transfer) for item in items}
        accepted_date = utcnow().date()
        destination_firearms = {}
        for item in items:
            if item.item_type != "firearm":
                continue
            source = source_by_item[item.id]
            snapshot = item.item_snapshot
            target = _prior_firearm_record_for_return(
                db, source_firearm=source, recipient=recipient,
            )
            returning = target is not None
            reactivation_details = None
            if target is not None:
                reactivation_details = _reactivate_firearm(
                    db, target=target, source=source, snapshot=snapshot,
                    item=item, transfer=transfer, accepted_date=accepted_date,
                )
            else:
                target = Firearm(
                    owner_id=recipient.id,
                    manufacturer_id=UUID(snapshot["manufacturer_id"]) if snapshot.get("manufacturer_id") else None,
                    caliber_id=UUID(snapshot["caliber_id"]) if snapshot.get("caliber_id") else None,
                    model=snapshot["model"], serial_number=snapshot.get("serial_number"),
                    firearm_type=FirearmType(snapshot["firearm_type"]),
                    manufacture_date=date.fromisoformat(snapshot["manufacture_date"]) if snapshot.get("manufacture_date") else None,
                    manufacture_date_precision=DatePrecision(snapshot["manufacture_date_precision"]),
                    obtained_date=accepted_date, obtained_date_precision=DatePrecision.EXACT,
                    purchase_price=item.total_price, purchase_currency=item.price_currency,
                    status=FirearmStatus.OWNED,
                    inherited_rounds_fired=snapshot["rounds_fired"],
                    notes=_combined_notes(snapshot, transfer.message),
                )
                db.add(target)
                db.flush()
            item.recipient_firearm_id = target.id
            destination_firearms[source.id] = target
            source.status = FirearmStatus.SOLD if item.total_price > 0 else FirearmStatus.TRANSFERRED
            db.add(AuditEvent(
                owner_id=transfer.sender_id, actor_user_id=recipient.id,
                entity_type="firearm", entity_id=source.id, action="transferred_out",
                changes={"transfer_id": str(transfer.id), "recipient_id": str(recipient.id), "status": source.status.value},
            ))
            db.add(AuditEvent(
                owner_id=recipient.id, actor_user_id=sender.id,
                entity_type="firearm", entity_id=target.id,
                action="transferred_back_in" if returning else "transferred_in",
                changes={
                    "transfer_id": str(transfer.id), "sender_id": str(sender.id),
                    "purchase_price": str(item.total_price), "reactivated": returning,
                    **(reactivation_details or {}),
                },
            ))

        for item in items:
            snapshot = item.item_snapshot
            if item.item_type == "accessory":
                source = source_by_item[item.id]
                source_firearm_id = source.firearm_id or source.included_with_firearm_id
                paired_firearm = destination_firearms.get(source_firearm_id)
                target = Accessory(
                    owner_id=recipient.id,
                    manufacturer_id=UUID(snapshot["manufacturer_id"]) if snapshot.get("manufacturer_id") else None,
                    name=snapshot["name"], quantity=item.quantity, model=snapshot.get("model"),
                    serial_number=snapshot.get("serial_number"), purchase_date=accepted_date,
                    purchase_price=item.total_price, purchase_currency=item.price_currency,
                    ownership_status="owned",
                    firearm_id=(paired_firearm.id if paired_firearm and source.firearm_id else None),
                    included_with_firearm_id=(
                        paired_firearm.id if paired_firearm and source.included_with_firearm_id else None
                    ),
                    notes=_combined_notes(snapshot, transfer.message),
                )
                db.add(target)
                db.flush()
                item.recipient_accessory_id = target.id
                full_record_transferred = item.quantity == source.quantity
                if full_record_transferred:
                    source.ownership_status = "sold" if item.total_price > 0 else "given"
                    source.firearm_id = None
                    source.included_with_firearm_id = None
                else:
                    source.quantity -= item.quantity
                db.add(AuditEvent(
                    owner_id=transfer.sender_id, actor_user_id=recipient.id,
                    entity_type="accessory", entity_id=source.id,
                    action="transferred_out" if full_record_transferred else "partial_transfer_out",
                    changes={
                        "transfer_id": str(transfer.id),
                        "recipient_id": str(recipient.id),
                        "status": source.ownership_status,
                        "quantity_transferred": item.quantity,
                        "quantity_remaining": source.quantity if not full_record_transferred else 0,
                    },
                ))
                db.add(AuditEvent(
                    owner_id=recipient.id, actor_user_id=sender.id,
                    entity_type="accessory", entity_id=target.id, action="transferred_in",
                    changes={"transfer_id": str(transfer.id), "sender_id": str(sender.id), "purchase_price": str(item.total_price)},
                ))
            elif item.item_type == "ammunition":
                source = source_by_item[item.id]
                before = get_physical_inventory(db, lot_id=source.id)
                outgoing_type = AmmoTransactionType.SOLD if item.total_price > 0 else AmmoTransactionType.GIVEN
                incoming_note = f"Inventory transfer from {sender.display_name}."
                outgoing_note = f"Inventory transfer to {recipient.display_name}."
                outgoing = AmmoInventoryTransaction(
                    ammo_lot_id=source.id, transaction_type=outgoing_type, quantity=item.quantity,
                    occurred_at=datetime.combine(accepted_date, time(hour=12), tzinfo=timezone.utc),
                    total_price=item.total_price, price_currency=item.price_currency, notes=outgoing_note,
                )
                new_lot = AmmoLot(
                    owner_id=recipient.id, ammo_product_id=source.ammo_product_id,
                    lot_number=source.lot_number, notes=_combined_notes(snapshot, transfer.message),
                )
                db.add_all([outgoing, new_lot])
                db.flush()
                incoming = AmmoInventoryTransaction(
                    ammo_lot_id=new_lot.id, transaction_type=AmmoTransactionType.ACQUIRED,
                    quantity=item.quantity,
                    occurred_at=datetime.combine(accepted_date, time(hour=12), tzinfo=timezone.utc),
                    total_price=item.total_price, price_currency=item.price_currency, notes=incoming_note,
                )
                db.add(incoming)
                db.flush()
                item.recipient_ammo_lot_id = new_lot.id
                db.add(AuditEvent(
                    owner_id=transfer.sender_id, actor_user_id=recipient.id,
                    entity_type="ammo_lot", entity_id=source.id, action="inventory_activity",
                    changes={"transfer_id": str(transfer.id), "transaction_id": str(outgoing.id),
                             "transaction_type": outgoing_type.value, "quantity": item.quantity,
                             "recipient_id": str(recipient.id), "total_price": str(item.total_price)},
                ))
                db.add(AuditEvent(
                    owner_id=recipient.id, actor_user_id=sender.id,
                    entity_type="ammo_lot", entity_id=new_lot.id, action="inventory_activity",
                    changes={"transfer_id": str(transfer.id), "transaction_id": str(incoming.id),
                             "transaction_type": "acquired", "quantity": item.quantity,
                             "sender_id": str(sender.id), "total_price": str(item.total_price)},
                ))
                queue_inventory_transition(
                    db, lot_id=source.id, transaction_id=outgoing.id,
                    before=before, after=before - item.quantity,
                )

        transferred_firearm_ids = [
            item.source_firearm_id for item in items
            if item.item_type == "firearm" and item.source_firearm_id is not None
        ]
        if transferred_firearm_ids:
            installed_items = db.scalars(select(Accessory).where(
                Accessory.owner_id == transfer.sender_id,
                Accessory.ownership_status == "owned",
                or_(
                    Accessory.firearm_id.in_(transferred_firearm_ids),
                    Accessory.included_with_firearm_id.in_(transferred_firearm_ids),
                ),
            ).order_by(Accessory.id).with_for_update()).all()
            for accessory in installed_items:
                previous_firearm_id = accessory.firearm_id
                previous_included_with_firearm_id = accessory.included_with_firearm_id
                accessory.firearm_id = None
                accessory.included_with_firearm_id = None
                db.add(AuditEvent(
                    owner_id=transfer.sender_id, actor_user_id=recipient.id,
                    entity_type="accessory", entity_id=accessory.id,
                    action="detached_after_firearm_transfer",
                    changes={
                        "transfer_id": str(transfer.id),
                        "previous_firearm_id": str(previous_firearm_id) if previous_firearm_id else None,
                        "previous_included_with_firearm_id": (
                            str(previous_included_with_firearm_id)
                            if previous_included_with_firearm_id else None
                        ),
                    },
                ))

        transfer.status = "accepted"
        transfer.responded_at = utcnow()
        transfer.completed_at = transfer.responded_at
        transfer.updated_at = transfer.responded_at
        _audit(db, transfer, recipient.id, "accepted", {"item_count": len(items)})
        _notify(
            db, user=sender, event_key=f"inventory-transfer:{transfer.id}:accepted:{sender.id}",
            title="Inventory transfer accepted",
            message=f"{recipient.display_name} accepted your inventory transfer.",
            action=f"/transfers/{transfer.id}",
        )
        db.commit()
        db.refresh(transfer)
        return transfer
    except Exception:
        db.rollback()
        raise


def respond_transfer(db: Session, *, transfer_id: UUID, actor: User, action: str) -> InventoryTransfer:
    if action == "accept":
        return accept_transfer(db, transfer_id=transfer_id, recipient=actor)
    try:
        transfer = db.scalar(select(InventoryTransfer).where(
            InventoryTransfer.id == transfer_id,
            (InventoryTransfer.sender_id == actor.id) if action == "cancel" else (InventoryTransfer.recipient_id == actor.id),
        ).with_for_update())
        if transfer is None:
            raise LookupError("Transfer request not found.")
        if transfer.status != "pending":
            raise ValueError("This transfer request is no longer pending.")
        if action == "cancel" and transfer.sender_id == actor.id:
            transfer.status = "cancelled"
            audit_action = "cancelled"
            target_id = transfer.recipient_id
            notice_title = "Inventory transfer cancelled"
            notice_message = f"{actor.display_name} cancelled the inventory transfer request."
        elif action == "reject" and transfer.recipient_id == actor.id:
            transfer.status = "rejected"
            audit_action = "rejected"
            target_id = transfer.sender_id
            notice_title = "Inventory transfer declined"
            notice_message = f"{actor.display_name} declined the inventory transfer request."
        else:
            raise LookupError("Transfer request not found.")
        transfer.responded_at = utcnow()
        transfer.updated_at = transfer.responded_at
        _audit(db, transfer, actor.id, audit_action, {})
        target = db.get(User, target_id)
        if target:
            _notify(db, user=target, event_key=f"inventory-transfer:{transfer.id}:{audit_action}:{target.id}",
                    title=notice_title, message=notice_message, action=f"/transfers/{transfer.id}")
        db.commit()
        db.refresh(transfer)
        return transfer
    except Exception:
        db.rollback()
        raise
