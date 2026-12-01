"""Accessory compatibility tests use synthetic in-memory data only."""
import importlib.util
from datetime import datetime, timezone
from decimal import Decimal
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from alembic.migration import MigrationContext
from alembic.operations import Operations
from jinja2 import Environment
from sqlalchemy import insert, select
from sqlalchemy.dialects import postgresql

import test_range_service as fixtures
from app.models.accessory import Accessory
from app.models.accessory_firearm_compatibility import accessory_firearm_compatibilities
from app.models.audit_event import AuditEvent
from app.models.caliber import Caliber
from app.models.firearm import Firearm
from app.models.inventory_transfer import InventoryTransferItem
from app.services import accessory_service
from app.services.inventory_transfer_service import create_transfer, respond_transfer
from app.services.shared_inventory_service import accessory_read_view


ROOT = Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "migrations/versions/b784130f7a7f_accessory_firearm_compatibility.py"


def load_migration():
    spec = importlib.util.spec_from_file_location("accessory_compatibility_revision", MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AccessoryCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.RangeServiceTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.db = self.f.db

    def test_create_and_update_manage_multiple_owned_firearms_and_audit_changes(self):
        accessory = accessory_service.create_accessory(
            self.db,
            owner_id=self.f.owner.id,
            name="30-round magazine",
            quantity=10,
            compatible_firearm_ids=[self.f.firearm.id, self.f.rifle.id],
        )

        self.assertEqual(
            {firearm.id for firearm in accessory_service.get_compatible_firearms(
                self.db, owner_id=self.f.owner.id, accessory_id=accessory.id,
            )},
            {self.f.firearm.id, self.f.rifle.id},
        )
        compatible = accessory_service.get_compatible_accessories(
            self.db, owner_id=self.f.owner.id, firearm_id=self.f.firearm.id,
        )
        self.assertEqual([(item.id, item.quantity) for item in compatible], [(accessory.id, 10)])

        accessory_service.update_accessory(
            self.db,
            owner_id=self.f.owner.id,
            actor_user_id=self.f.owner.id,
            accessory_id=accessory.id,
            name=accessory.name,
            quantity=accessory.quantity,
            compatible_firearm_ids=[self.f.rifle.id],
        )
        audit = self.db.scalar(
            select(AuditEvent).where(AuditEvent.entity_id == accessory.id)
        )
        self.assertEqual(
            {firearm.id for firearm in accessory_service.get_compatible_firearms(
                self.db, owner_id=self.f.owner.id, accessory_id=accessory.id,
            )},
            {self.f.rifle.id},
        )
        self.assertEqual(
            audit.changes["compatible_firearm_ids"]["old"],
            sorted([str(self.f.firearm.id), str(self.f.rifle.id)]),
        )
        self.assertEqual(audit.changes["compatible_firearm_ids"]["new"], [str(self.f.rifle.id)])

    def test_service_rejects_cross_owner_firearm_selection(self):
        with self.assertRaisesRegex(LookupError, "compatible firearms"):
            accessory_service.create_accessory(
                self.db,
                owner_id=self.f.owner.id,
                name="Magazine",
                compatible_firearm_ids=[self.f.foreign_firearm.id],
            )
        self.assertEqual(self.db.scalars(select(Accessory)).all(), [])

    def test_compatibility_queries_filter_both_sides_by_owner(self):
        own_accessory = Accessory(owner_id=self.f.owner.id, name="Owner magazine", quantity=10)
        other_accessory = Accessory(owner_id=self.f.other.id, name="Other magazine", quantity=4)
        self.db.add_all([own_accessory, other_accessory])
        self.db.flush()
        self.db.execute(insert(accessory_firearm_compatibilities).values([
            {"accessory_id": own_accessory.id, "firearm_id": self.f.firearm.id},
            {"accessory_id": own_accessory.id, "firearm_id": self.f.foreign_firearm.id},
            {"accessory_id": other_accessory.id, "firearm_id": self.f.firearm.id},
        ]))
        self.db.commit()

        firearms = accessory_service.get_compatible_firearms(
            self.db, owner_id=self.f.owner.id, accessory_id=own_accessory.id,
        )
        accessories = accessory_service.get_compatible_accessories(
            self.db, owner_id=self.f.owner.id, firearm_id=self.f.firearm.id,
        )
        self.assertEqual([item.id for item in firearms], [self.f.firearm.id])
        self.assertEqual([item.id for item in accessories], [own_accessory.id])

    def test_shared_projection_only_exposes_owner_compatible_firearms(self):
        accessory = Accessory(owner_id=self.f.owner.id, name="Magazine", quantity=1)
        self.db.add(accessory)
        self.db.flush()
        view = accessory_read_view(
            accessory,
            owner_id=self.f.owner.id,
            compatible_firearms=[self.f.firearm, self.f.foreign_firearm],
        )
        self.assertEqual([firearm.id for firearm in view.compatible_firearms], [self.f.firearm.id])
        self.assertFalse(hasattr(view, "serial_number"))
        self.assertFalse(hasattr(view, "storage_location"))

    def test_transfer_out_return_and_regular_transfer_in_keep_compatibility_owner_scoped(self):
        """Compatibility stays with source records; transfers don't copy links."""
        caliber_45 = Caliber(id=fixtures.uuid4(), name=".45 ACP")
        self.db.add(caliber_45)
        self.db.flush()
        self.f.firearm.model = "M&P 9mm"
        self.f.rifle.model = "M4A1 .223/5.56"
        self.f.foreign_firearm.model = "1911 .45 ACP"
        self.f.foreign_firearm.caliber_id = caliber_45.id
        extra_m_and_p = Firearm(
            owner_id=self.f.owner.id, model="M&P 9mm second",
            caliber_id=self.f.nine.id,
        )
        extra_m4 = Firearm(
            owner_id=self.f.owner.id, model="M4A1 .223/5.56 second",
            caliber_id=self.f.rifle_caliber.id,
        )
        self.db.add_all([extra_m_and_p, extra_m4])
        self.db.flush()

        m_and_p_mags = accessory_service.create_accessory(
            self.db, owner_id=self.f.owner.id, name="8-round 9mm magazine",
            quantity=3, compatible_firearm_ids=[self.f.firearm.id],
        )
        m4_mags = accessory_service.create_accessory(
            self.db, owner_id=self.f.owner.id, name="30-round 5.56 magazine",
            quantity=15, compatible_firearm_ids=[self.f.rifle.id],
        )
        mag_1911 = accessory_service.create_accessory(
            self.db, owner_id=self.f.other.id, name="10-round .45 magazine",
            quantity=1, included_with_firearm_id=self.f.foreign_firearm.id,
            compatible_firearm_ids=[self.f.foreign_firearm.id],
        )
        self.db.commit()

        with patch("app.services.inventory_transfer_service.utcnow", return_value=datetime(2026, 11, 1, tzinfo=timezone.utc)):
            first = create_transfer(
                self.db, sender=self.f.owner, recipient_identity=self.f.other.email,
                message=None, selections=[
                    {"item_type": "firearm", "record_id": self.f.firearm.id,
                     "price_mode": "total", "price_value": Decimal("450.00")},
                    {"item_type": "firearm", "record_id": self.f.rifle.id,
                     "price_mode": "total", "price_value": Decimal("800.00")},
                    {"item_type": "accessory", "record_id": m_and_p_mags.id,
                     "quantity": 1, "price_mode": "total", "price_value": Decimal("10.00")},
                    {"item_type": "accessory", "record_id": m4_mags.id,
                     "quantity": 3, "price_mode": "total", "price_value": Decimal("45.00")},
                ],
            )
            respond_transfer(self.db, transfer_id=first.id, actor=self.f.other, action="accept")

        first_items = self.db.scalars(select(InventoryTransferItem).where(
            InventoryTransferItem.transfer_id == first.id
        )).all()
        b_m4 = next(item.recipient_firearm for item in first_items if item.item_type == "firearm" and item.source_firearm_id == self.f.rifle.id)
        b_mp_mag = next(item.recipient_accessory for item in first_items if item.item_type == "accessory" and item.source_accessory_id == m_and_p_mags.id)
        b_m4_mag = next(item.recipient_accessory for item in first_items if item.item_type == "accessory" and item.source_accessory_id == m4_mags.id)
        self.assertEqual(m_and_p_mags.quantity, 2)
        self.assertEqual(m4_mags.quantity, 12)
        self.assertEqual(
            {item.id for item in accessory_service.get_compatible_accessories(
                self.db, owner_id=self.f.owner.id, firearm_id=self.f.rifle.id,
            )},
            {m4_mags.id},
        )
        self.assertEqual(b_mp_mag.compatible_firearms, [])
        self.assertEqual(b_m4_mag.compatible_firearms, [])

        # The stated return has four 5.56 magazines although B received three;
        # model one additional magazine acquired during the month.
        b_extra_556_mag = accessory_service.create_accessory(
            self.db, owner_id=self.f.other.id, name="30-round 5.56 magazine",
            quantity=1, compatible_firearm_ids=[b_m4.id],
        )
        self.db.commit()
        return_time = datetime(2026, 12, 1, tzinfo=timezone.utc)
        with patch("app.services.inventory_transfer_service.utcnow", return_value=return_time):
            returned = create_transfer(
                self.db, sender=self.f.other, recipient_identity=self.f.owner.email,
                message=None, selections=[
                    {"item_type": "firearm", "record_id": b_m4.id,
                     "price_mode": "total", "price_value": Decimal("700.00")},
                    {"item_type": "firearm", "record_id": self.f.foreign_firearm.id,
                     "price_mode": "total", "price_value": Decimal("300.00")},
                    {"item_type": "accessory", "record_id": b_m4_mag.id,
                     "quantity": 3, "price_mode": "total", "price_value": Decimal("0.00")},
                    {"item_type": "accessory", "record_id": b_extra_556_mag.id,
                     "quantity": 1, "price_mode": "total", "price_value": Decimal("0.00")},
                    {"item_type": "accessory", "record_id": b_mp_mag.id,
                     "quantity": 1, "price_mode": "total", "price_value": Decimal("0.00")},
                    {"item_type": "accessory", "record_id": mag_1911.id,
                     "quantity": 1, "price_mode": "total", "price_value": Decimal("0.00")},
                ],
            )
            respond_transfer(self.db, transfer_id=returned.id, actor=self.f.owner, action="accept")

        self.db.refresh(self.f.rifle)
        self.db.refresh(self.f.firearm)
        self.db.refresh(self.f.foreign_firearm)
        self.assertEqual(self.f.rifle.status.value, "owned")
        self.assertEqual(self.f.firearm.status.value, "sold")
        self.assertEqual(self.f.foreign_firearm.status.value, "sold")
        self.assertEqual(self.f.rifle.purchase_price, Decimal("700.00"))
        self.assertEqual(self.f.foreign_firearm.owner_id, self.f.other.id)
        self.assertEqual(
            [(item.id, item.quantity) for item in accessory_service.get_compatible_accessories(
                self.db, owner_id=self.f.owner.id, firearm_id=self.f.rifle.id,
            )],
            [(m4_mags.id, 12)],
        )
        incoming_accessory_items = self.db.scalars(select(InventoryTransferItem).where(
            InventoryTransferItem.transfer_id == returned.id,
            InventoryTransferItem.item_type == "accessory",
        )).all()
        self.assertEqual(len(incoming_accessory_items), 4)
        self.assertTrue(all(
            not item.recipient_accessory.compatible_firearms
            for item in incoming_accessory_items
        ))
        self.assertEqual(b_m4.status.value, "sold")
        self.assertEqual(b_extra_556_mag.ownership_status, "given")

    def test_migration_creates_composite_key_cascading_foreign_keys_and_reverse_index(self):
        migration = load_migration()
        self.assertEqual(migration.revision, "b784130f7a7f")
        self.assertEqual(migration.down_revision, "f62a19d30c84")

        output = StringIO()
        context = MigrationContext.configure(
            dialect=postgresql.dialect(),
            opts={"as_sql": True, "output_buffer": output},
        )
        with patch.object(migration, "op", Operations(context)):
            migration.upgrade()
        sql = output.getvalue().lower()
        self.assertIn("create table accessory_firearm_compatibilities", sql)
        self.assertIn("primary key (accessory_id, firearm_id)", sql)
        self.assertEqual(sql.count("on delete cascade"), 2)
        self.assertIn("ix_accessory_firearm_compatibilities_firearm_id", sql)

    def test_migration_downgrade_refuses_to_drop_existing_compatibility_data(self):
        migration = load_migration()

        class FakeOperations:
            dropped = []

            def __init__(self, count):
                self.count = count

            def get_bind(self):
                return SimpleNamespace(
                    execute=lambda _statement: SimpleNamespace(scalar_one=lambda: self.count)
                )

            def drop_index(self, *args, **kwargs):
                self.dropped.append((args, kwargs))

            def drop_table(self, *args, **kwargs):
                self.dropped.append((args, kwargs))

        operation = FakeOperations(1)
        with patch.object(migration, "op", operation):
            with self.assertRaisesRegex(RuntimeError, "compatibility links exist"):
                migration.downgrade()
        self.assertEqual(operation.dropped, [])

    def test_forms_and_detail_views_keep_compatibility_separate_and_collapsible(self):
        environment = Environment()
        for relative in (
            "app/templates/accessories/new.html",
            "app/templates/accessories/edit.html",
            "app/templates/accessories/detail.html",
            "app/templates/shared/accessory_detail.html",
            "app/templates/firearms/detail.html",
            "app/templates/shared/firearm_detail.html",
        ):
            environment.parse((ROOT / relative).read_text())

        form = (ROOT / "app/templates/accessories/new.html").read_text()
        self.assertIn('id="compatible-firearms-picker"', form)
        self.assertIn('class="compatible-firearm-checkbox"', form)
        self.assertIn("Compatibility describes fit", form)
        accessory_detail = (ROOT / "app/templates/accessories/detail.html").read_text()
        self.assertIn("<details class=\"record-detail-card compatibility-disclosure\">", accessory_detail)
        firearm_detail = (ROOT / "app/templates/firearms/detail.html").read_text()
        self.assertIn("records · {{ compatible_accessory_item_count }} items", firearm_detail)
        self.assertIn("Quantity {{ accessory.quantity }}", firearm_detail)


if __name__ == "__main__":
    unittest.main()
