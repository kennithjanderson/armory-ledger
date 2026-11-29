"""Owner-scoped transfer behavior on synthetic in-memory SQLite data."""
import ast
import importlib.util
import unittest
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import test_range_service as fixtures
from sqlalchemy import func, select
from sqlalchemy.dialects import postgresql
from alembic.migration import MigrationContext
from alembic.operations import Operations
from jinja2 import Environment, FileSystemLoader

from app.models.accessory import Accessory
from app.models.ammo_inventory_transaction import AmmoInventoryTransaction, AmmoTransactionType
from app.models.ammo_lot import AmmoLot
from app.models.inventory_transfer import InventoryTransfer, InventoryTransferItem
from app.models.notification import NotificationEvent, NotificationRecipient
from app.services.ammo_inventory_service import get_physical_inventory
from app.services.inventory_transfer_service import create_transfer, respond_transfer
from app.services.ammunition_service import calculate_acquisition_total


ROOT = Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "migrations/versions/f62a19d30c84_inventory_transfers_and_purchase_costs.py"


class InventoryTransferTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.RangeServiceTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.db = self.f.db

    def test_request_is_pending_and_notifies_recipient_without_changing_inventory(self):
        before = get_physical_inventory(self.db, lot_id=self.f.lot.id)
        transfer = create_transfer(
            self.db, sender=self.f.owner, recipient_identity=self.f.other.email,
            message="Private handoff details", selections=[{
                "item_type": "ammunition", "record_id": self.f.lot.id,
                "quantity": 25, "price_mode": "total", "price_value": Decimal("15.00"),
            }],
        )

        self.assertEqual(transfer.status, "pending")
        self.assertEqual(get_physical_inventory(self.db, lot_id=self.f.lot.id), before)
        item = self.db.scalar(select(InventoryTransferItem).where(
            InventoryTransferItem.transfer_id == transfer.id
        ))
        self.assertEqual(item.total_price, Decimal("15.00"))
        event = self.db.scalar(select(NotificationEvent).where(
            NotificationEvent.kind == "inventory_transfer"
        ))
        recipient = self.db.scalar(select(NotificationRecipient).where(
            NotificationRecipient.event_id == event.id,
            NotificationRecipient.user_id == self.f.other.id,
        ))
        self.assertTrue(recipient.in_app)
        self.assertEqual(recipient.email_state, "disabled")

    def test_accept_transfers_firearm_accessory_and_preserves_cumulative_rounds(self):
        self.f.firearm.inherited_rounds_fired = 120
        installed = Accessory(
            id=fixtures.uuid4(), owner_id=self.f.owner.id, name="Optic",
            quantity=2, firearm_id=self.f.firearm.id,
        )
        retained = Accessory(
            id=fixtures.uuid4(), owner_id=self.f.owner.id, name="Retained sling",
            quantity=1, included_with_firearm_id=self.f.firearm.id,
        )
        self.db.add_all([installed, retained])
        self.db.commit()

        transfer = create_transfer(
            self.db, sender=self.f.owner, recipient_identity=self.f.other.email,
            message=None, selections=[
                {"item_type": "firearm", "record_id": self.f.firearm.id,
                 "price_mode": "total", "price_value": Decimal("500.00")},
                {"item_type": "accessory", "record_id": installed.id,
                 "quantity": 1, "price_mode": "total", "price_value": Decimal("0.00")},
            ],
        )

        respond_transfer(self.db, transfer_id=transfer.id, actor=self.f.other, action="accept")
        self.db.refresh(transfer)
        self.db.refresh(self.f.firearm)
        self.db.refresh(installed)
        self.db.refresh(retained)
        item_by_type = {
            row.item_type: row for row in self.db.scalars(select(InventoryTransferItem).where(
                InventoryTransferItem.transfer_id == transfer.id
            )).all()
        }
        received_firearm = item_by_type["firearm"].recipient_firearm
        received_accessory = item_by_type["accessory"].recipient_accessory

        self.assertEqual(transfer.status, "accepted")
        self.assertEqual(self.f.firearm.status.value, "sold")
        self.assertEqual(received_firearm.owner_id, self.f.other.id)
        self.assertEqual(received_firearm.inherited_rounds_fired, 120)
        self.assertEqual(received_firearm.purchase_price, Decimal("500.00"))
        self.assertEqual(received_accessory.owner_id, self.f.other.id)
        self.assertEqual(received_accessory.quantity, 1)
        self.assertEqual(received_accessory.firearm_id, received_firearm.id)
        self.assertEqual(installed.quantity, 1)
        self.assertEqual(installed.ownership_status, "owned")
        self.assertIsNone(installed.firearm_id)
        self.assertEqual(retained.included_with_firearm_id, None)

    def test_month_later_firearm_return_reactivates_original_and_keeps_range_history(self):
        firearm = self.f.firearm
        firearm.model = "M&P 9mm"
        magazines = Accessory(
            id=fixtures.uuid4(), owner_id=self.f.owner.id, name="8-round magazine",
            quantity=2, included_with_firearm_id=firearm.id,
        )
        self.db.add(magazines)
        self.db.commit()

        first_date = datetime(2026, 10, 1, 18, 0, tzinfo=timezone.utc)
        with patch("app.services.inventory_transfer_service.utcnow", return_value=first_date):
            first = create_transfer(
                self.db, sender=self.f.owner, recipient_identity=self.f.other.email,
                message=None, selections=[
                    {"item_type": "firearm", "record_id": firearm.id,
                     "price_mode": "total", "price_value": Decimal("400.00")},
                    {"item_type": "accessory", "record_id": magazines.id,
                     "quantity": 1, "price_mode": "total", "price_value": Decimal("0.00")},
                    {"item_type": "ammunition", "record_id": self.f.lot.id,
                     "quantity": 50, "price_mode": "total", "price_value": Decimal("25.00")},
                ],
            )
            respond_transfer(self.db, transfer_id=first.id, actor=self.f.other, action="accept")

        first_items = self.db.scalars(select(InventoryTransferItem).where(
            InventoryTransferItem.transfer_id == first.id
        )).all()
        first_by_type = {item.item_type: item for item in first_items}
        firearm_b = first_by_type["firearm"].recipient_firearm
        magazine_b = first_by_type["accessory"].recipient_accessory
        ammo_b = first_by_type["ammunition"].recipient_ammo_lot
        extra_magazine_b = Accessory(
            id=fixtures.uuid4(), owner_id=self.f.other.id,
            name="8-round magazine", quantity=1,
            included_with_firearm_id=firearm_b.id,
        )
        self.db.add(extra_magazine_b)
        self.db.commit()

        range_session = fixtures.create_range_session(
            self.db, owner_id=self.f.other.id, actor_user_id=self.f.other.id,
            occurred_date=date(2026, 10, 15), location="Test range", notes=None,
            firearms=[fixtures.RangeFirearmInput(
                firearm_b.id,
                ammo_usage=[fixtures.RangeAmmoUsageInput(
                    fixtures.RangeAmmoSourceType.INVENTORY, 50,
                    ammo_lot_id=ammo_b.id,
                )],
            )],
        )

        return_date = datetime(2026, 11, 1, 18, 0, tzinfo=timezone.utc)
        with patch("app.services.inventory_transfer_service.utcnow", return_value=return_date):
            returned_transfer = create_transfer(
                self.db, sender=self.f.other, recipient_identity=self.f.owner.email,
                message=None, selections=[
                    {"item_type": "firearm", "record_id": firearm_b.id,
                     "price_mode": "total", "price_value": Decimal("200.00")},
                    {"item_type": "accessory", "record_id": magazine_b.id,
                     "quantity": 1, "price_mode": "total", "price_value": Decimal("0.00")},
                    {"item_type": "accessory", "record_id": extra_magazine_b.id,
                     "quantity": 1, "price_mode": "total", "price_value": Decimal("0.00")},
                ],
            )
            respond_transfer(
                self.db, transfer_id=returned_transfer.id,
                actor=self.f.owner, action="accept",
            )

        firearm_return_item = self.db.scalar(select(InventoryTransferItem).where(
            InventoryTransferItem.transfer_id == returned_transfer.id,
            InventoryTransferItem.item_type == "firearm",
        ))
        self.db.refresh(firearm)
        self.db.refresh(firearm_b)
        self.assertEqual(firearm_return_item.recipient_firearm_id, firearm.id)
        self.assertEqual(firearm.status.value, "owned")
        self.assertEqual(firearm.obtained_date, date(2026, 11, 1))
        self.assertEqual(firearm.purchase_price, Decimal("200.00"))
        self.assertEqual(firearm.inherited_rounds_fired, 50)
        self.assertEqual(
            fixtures.get_firearm_recorded_rounds(
                self.db, owner_id=self.f.owner.id, firearm_id=firearm.id,
            ),
            50,
        )
        self.assertEqual(firearm_b.status.value, "sold")
        self.assertEqual(get_physical_inventory(self.db, lot_id=self.f.lot.id), 50)
        self.assertEqual(get_physical_inventory(self.db, lot_id=ammo_b.id), 0)
        self.assertEqual(self.db.scalar(select(func.count()).select_from(
            fixtures.RangeSession
        ).where(fixtures.RangeSession.owner_id == self.f.other.id)), 1)
        self.assertEqual(range_session.owner_id, self.f.other.id)
        self.assertEqual(self.db.scalar(select(func.count()).select_from(
            InventoryTransferItem
        ).where(
            InventoryTransferItem.item_type == "firearm",
            InventoryTransferItem.source_firearm_id == firearm.id,
        )), 1)
        self.assertEqual(self.db.scalar(select(func.count()).select_from(
            InventoryTransferItem
        ).where(
            InventoryTransferItem.item_type == "firearm",
            InventoryTransferItem.recipient_firearm_id == firearm.id,
        )), 1)

    def test_ammo_bulk_price_is_stored_as_total_and_source_balance_is_debited(self):
        transfer = create_transfer(
            self.db, sender=self.f.owner, recipient_identity=self.f.other.email,
            message=None, selections=[{
                "item_type": "ammunition", "record_id": self.f.lot.id,
                "quantity": 50, "price_mode": "total", "price_value": Decimal("20.00"),
            }],
        )
        respond_transfer(self.db, transfer_id=transfer.id, actor=self.f.other, action="accept")
        item = self.db.scalar(select(InventoryTransferItem).where(
            InventoryTransferItem.transfer_id == transfer.id
        ))
        destination_lot = item.recipient_ammo_lot

        self.assertEqual(item.total_price, Decimal("20.00"))
        self.assertEqual(get_physical_inventory(self.db, lot_id=self.f.lot.id), 50)
        self.assertEqual(get_physical_inventory(self.db, lot_id=destination_lot.id), 50)
        outgoing = self.db.scalar(select(AmmoInventoryTransaction).where(
            AmmoInventoryTransaction.ammo_lot_id == self.f.lot.id,
            AmmoInventoryTransaction.transaction_type == AmmoTransactionType.SOLD,
        ))
        incoming = self.db.scalar(select(AmmoInventoryTransaction).where(
            AmmoInventoryTransaction.ammo_lot_id == destination_lot.id,
            AmmoInventoryTransaction.transaction_type == AmmoTransactionType.ACQUIRED,
        ))
        self.assertEqual(outgoing.total_price, Decimal("20.00"))
        self.assertEqual(incoming.total_price, Decimal("20.00"))

    def test_ammo_price_input_supports_total_per_round_unknown_and_bounds(self):
        self.assertEqual(
            calculate_acquisition_total(125, "total", Decimal("65.00")),
            Decimal("65.00"),
        )
        self.assertEqual(
            calculate_acquisition_total(125, "per_round", Decimal("0.60")),
            Decimal("75.00"),
        )
        self.assertIsNone(calculate_acquisition_total(125, "total", None))
        with self.assertRaises(ValueError):
            calculate_acquisition_total(125, "per_round", Decimal("9999999999.99"))

    def test_transfer_recipient_cannot_accept_another_users_request(self):
        transfer = create_transfer(
            self.db, sender=self.f.owner, recipient_identity=self.f.other.email,
            message=None, selections=[{
                "item_type": "firearm", "record_id": self.f.firearm.id,
                "price_mode": "total", "price_value": Decimal("0.00"),
            }],
        )
        with self.assertRaises(LookupError):
            respond_transfer(self.db, transfer_id=transfer.id, actor=self.f.owner, action="accept")
        self.assertEqual(transfer.status, "pending")

    def test_recipient_can_decline_and_sender_can_cancel_pending_requests(self):
        def make_request():
            return create_transfer(
                self.db, sender=self.f.owner, recipient_identity=self.f.other.email,
                message=None, selections=[{
                    "item_type": "firearm", "record_id": self.f.firearm.id,
                    "price_mode": "total", "price_value": Decimal("0.00"),
                }],
            )

        declined = make_request()
        respond_transfer(self.db, transfer_id=declined.id, actor=self.f.other, action="reject")
        self.assertEqual(declined.status, "rejected")
        cancelled = make_request()
        respond_transfer(self.db, transfer_id=cancelled.id, actor=self.f.owner, action="cancel")
        self.assertEqual(cancelled.status, "cancelled")
        self.assertEqual(self.f.firearm.status.value, "owned")

    def test_stale_firearm_request_is_rejected_without_partial_changes(self):
        transfer = create_transfer(
            self.db, sender=self.f.owner, recipient_identity=self.f.other.email,
            message=None, selections=[{
                "item_type": "firearm", "record_id": self.f.firearm.id,
                "price_mode": "total", "price_value": Decimal("50.00"),
            }],
        )
        self.f.firearm.model = "Changed after request"
        self.f.firearm.updated_at = self.f.firearm.updated_at + timedelta(seconds=2)
        self.db.commit()

        with self.assertRaisesRegex(ValueError, "changed after this request"):
            respond_transfer(self.db, transfer_id=transfer.id, actor=self.f.other, action="accept")
        self.db.refresh(self.f.firearm)
        self.db.refresh(transfer)
        self.assertEqual(self.f.firearm.status.value, "owned")
        self.assertEqual(transfer.status, "pending")
        self.assertEqual(self.db.scalar(select(InventoryTransferItem.recipient_firearm_id).where(
            InventoryTransferItem.transfer_id == transfer.id
        )), None)

    def test_failed_acceptance_rolls_back_all_source_and_recipient_changes(self):
        transfer = create_transfer(
            self.db, sender=self.f.owner, recipient_identity=self.f.other.email,
            message=None, selections=[{
                "item_type": "firearm", "record_id": self.f.firearm.id,
                "price_mode": "total", "price_value": Decimal("50.00"),
            }],
        )
        with patch.object(self.db, "commit", side_effect=RuntimeError("synthetic failure")):
            with self.assertRaisesRegex(RuntimeError, "synthetic failure"):
                respond_transfer(self.db, transfer_id=transfer.id, actor=self.f.other, action="accept")

        self.db.refresh(self.f.firearm)
        self.db.refresh(transfer)
        self.assertEqual(self.f.firearm.status.value, "owned")
        self.assertEqual(transfer.status, "pending")
        self.assertIsNone(self.db.scalar(select(InventoryTransferItem.recipient_firearm_id).where(
            InventoryTransferItem.transfer_id == transfer.id
        )))

    def test_migration_parent_and_downgrade_order(self):
        spec = importlib.util.spec_from_file_location("inventory_transfer_revision", MIGRATION)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        self.assertEqual(migration.revision, "f62a19d30c84")
        self.assertEqual(migration.down_revision, "7d21b4a6c903")
        source = MIGRATION.read_text()
        self.assertLess(source.index('op.drop_table("inventory_transfer_items")'),
                        source.index('op.drop_table("inventory_transfers")'))
        self.assertIn('sa.Numeric(12, 2)', source)
        self.assertIn('sa.Column("inherited_rounds_fired", sa.Integer()', source)

    def test_migration_compiles_postgresql_schema_without_applying_it(self):
        spec = importlib.util.spec_from_file_location("inventory_transfer_ddl_revision", MIGRATION)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        output = StringIO()
        context = MigrationContext.configure(
            dialect=postgresql.dialect(),
            opts={"as_sql": True, "output_buffer": output},
        )
        with patch.object(migration, "op", Operations(context)):
            migration.upgrade()
        sql = output.getvalue().lower()
        self.assertIn("create table inventory_transfers", sql)
        self.assertIn("create table inventory_transfer_items", sql)
        self.assertIn("create table inventory_transfer_audit_events", sql)
        self.assertIn("numeric(12, 2)", sql)
        self.assertIn("inherited_rounds_fired", sql)

    def test_downgrade_refuses_to_drop_transfer_or_purchase_history(self):
        spec = importlib.util.spec_from_file_location("inventory_transfer_guard_revision", MIGRATION)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)

        class Result:
            def scalar_one(self):
                return True

        class Bind:
            def execute(self, _statement):
                return Result()

        with patch.object(migration, "op", SimpleNamespace(get_bind=lambda: Bind())):
            with self.assertRaisesRegex(RuntimeError, "transfer history"):
                migration.downgrade()

    def test_router_mutations_require_login_and_csrf_and_scope_participants(self):
        from app.api.transfers import router as transfer_router

        source = (ROOT / "app/api/transfers.py").read_text()
        tree = ast.parse(source)
        routes = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                  and node.name in {"transfer_create", "transfer_accept", "transfer_reject", "transfer_cancel"}]
        self.assertEqual(len(routes), 4)
        for route in routes:
            text = ast.get_source_segment(source, route)
            self.assertIn("Depends(get_current_user)", text)
        self.assertEqual(source.count("dependencies=[Depends(require_csrf)]"), 4)
        self.assertIn("InventoryTransfer.sender_id == user.id", source)
        self.assertIn("InventoryTransfer.recipient_id == user.id", source)
        service = (ROOT / "app/services/inventory_transfer_service.py").read_text()
        self.assertIn('"source_firearm_id"', service)
        self.assertIn('"source_ammo_lot_id"', service)
        self.assertIn("Accessory.owner_id == sender.id", service)
        registered_paths = {route.path for route in transfer_router.routes}
        self.assertTrue({
            "/transfers", "/transfers/new", "/transfers/{transfer_id}",
            "/api/transfers", "/api/transfers/{transfer_id}/accept",
            "/api/transfers/{transfer_id}/reject", "/api/transfers/{transfer_id}/cancel",
        }.issubset(registered_paths))

    def test_transfer_templates_compile_with_shared_base_template(self):
        templates = Environment(
            loader=FileSystemLoader(ROOT / "app/templates"),
            autoescape=True,
        )
        templates.filters["format_money_amount"] = lambda value, currency=None: str(value)
        for name in ("transfers/list.html", "transfers/new.html", "transfers/detail.html"):
            with self.subTest(template=name):
                templates.get_template(name)


if __name__ == "__main__":
    unittest.main()
