"""Static migration and ownership-boundary checks for included accessories."""
import ast
import asyncio
import importlib.util
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy.dialects import postgresql
from jinja2 import Environment


ROOT = Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "migrations/versions/7d21b4a6c903_accessory_inclusion_provenance.py"


def load_migration():
    spec = importlib.util.spec_from_file_location("accessory_inclusion_revision", MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AccessoryInclusionTests(unittest.TestCase):
    class FakeDatabase:
        def __init__(self, firearm=None, fail_commit=False, scalar_result=None):
            self.firearm = firearm
            self.fail_commit = fail_commit
            self.scalar_result = scalar_result
            self.added = []
            self.commits = 0
            self.rolled_back = False

        def add(self, record):
            self.added.append(record)

        def flush(self):
            from app.models.firearm import Firearm

            for record in self.added:
                if isinstance(record, Firearm) and record.id is None:
                    record.id = uuid4()

        def commit(self):
            self.commits += 1
            if self.fail_commit:
                raise RuntimeError("synthetic commit failure")

        def rollback(self):
            self.rolled_back = True

        def refresh(self, _record):
            return None

        def scalar(self, _statement):
            if "inventory_transfer_items" in str(_statement):
                return None
            return self.scalar_result if self.scalar_result is not None else self.firearm

        def scalars(self, _statement):
            return SimpleNamespace(all=lambda: [])

    def test_migration_adds_nullable_owner_independent_provenance_reference(self):
        migration = load_migration()
        self.assertEqual(migration.revision, "7d21b4a6c903")
        self.assertEqual(migration.down_revision, "9a8f30d1c2e7")

        output = StringIO()
        context = MigrationContext.configure(
            dialect=postgresql.dialect(),
            opts={"as_sql": True, "output_buffer": output},
        )
        with patch.object(migration, "op", Operations(context)):
            migration.upgrade()
        sql = output.getvalue().lower()
        self.assertIn("add column included_with_firearm_id uuid", sql)
        self.assertIn("foreign key(included_with_firearm_id) references firearms (id) on delete set null", sql)
        self.assertIn("ix_accessories_included_with_firearm_id", sql)

    def test_downgrade_removes_only_the_added_reference(self):
        migration = load_migration()
        output = StringIO()
        context = MigrationContext.configure(
            dialect=postgresql.dialect(),
            opts={"as_sql": True, "output_buffer": output},
        )
        with patch.object(migration, "op", Operations(context)):
            migration.downgrade()
        sql = output.getvalue().lower()
        self.assertIn("drop index ix_accessories_included_with_firearm_id", sql)
        self.assertIn("drop constraint fk_accessories_included_with_firearm_id_firearms", sql)
        self.assertIn("drop column included_with_firearm_id", sql)

    def test_service_checks_ownership_for_installed_and_included_firearms(self):
        source = (ROOT / "app/services/accessory_service.py").read_text()
        tree = ast.parse(source)
        helper = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "_get_owned_firearm")
        helper_text = ast.get_source_segment(source, helper)
        self.assertIn("Firearm.owner_id == owner_id", helper_text)
        for function_name in ("create_accessory", "update_accessory"):
            function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == function_name)
            function_text = ast.get_source_segment(source, function)
            self.assertIn("if included_with_firearm_id is not None", function_text)
            self.assertIn("firearm_id=included_with_firearm_id", function_text)

    def test_firearm_endpoints_create_included_records_in_same_transaction(self):
        source = (ROOT / "app/api/firearms.py").read_text()
        tree = ast.parse(source)
        for function_name in ("firearm_create", "firearm_update"):
            function = next(node for node in tree.body if isinstance(node, ast.AsyncFunctionDef) and node.name == function_name)
            function_text = ast.get_source_segment(source, function)
            self.assertIn("owner_id=current_user.id", function_text)
            self.assertIn("included_with_firearm_id=firearm.id", function_text)
            self.assertIn("db.commit()", function_text)

    def test_firearm_create_creates_accessory_records_atomically(self):
        from app.api.firearms import FirearmCreateRequest, firearm_create
        from app.models.accessory import Accessory
        from app.models.firearm import FirearmType

        owner_id = uuid4()
        manufacturer_id = uuid4()
        db = self.FakeDatabase(scalar_result=SimpleNamespace(id=manufacturer_id))
        response = asyncio.run(firearm_create(
            FirearmCreateRequest(
                model="Mete SFT",
                firearm_type=FirearmType.HANDGUN,
                included_accessories=[
                    {
                        "name": "18-round magazine",
                        "quantity": 2,
                        "manufacturer_id": manufacturer_id,
                        "model": "Canik 18",
                        "serial_number": "MAG-123",
                    },
                    {"name": "Holster", "quantity": 1},
                ],
            ),
            current_user=SimpleNamespace(id=owner_id),
            db=db,
        ))

        firearm = next(record for record in db.added if record.__class__.__name__ == "Firearm")
        accessories = [record for record in db.added if isinstance(record, Accessory)]
        self.assertTrue(response["success"])
        self.assertEqual(db.commits, 1)
        self.assertEqual(len(accessories), 2)
        self.assertTrue(all(item.owner_id == owner_id for item in accessories))
        self.assertTrue(all(item.included_with_firearm_id == firearm.id for item in accessories))
        self.assertEqual([(item.name, item.quantity) for item in accessories], [
            ("18-round magazine", 2), ("Holster", 1),
        ])
        self.assertEqual(accessories[0].manufacturer_id, manufacturer_id)
        self.assertEqual(accessories[0].model, "Canik 18")
        self.assertEqual(accessories[0].serial_number, "MAG-123")

    def test_firearm_edit_can_add_accessories_without_other_firearm_changes(self):
        from app.api.firearms import FirearmUpdateRequest, firearm_update
        from app.models.accessory import Accessory
        from app.models.firearm import Firearm, FirearmStatus, FirearmType, DatePrecision

        owner_id = uuid4()
        firearm = Firearm(
            id=uuid4(), owner_id=owner_id, model="Mete SFT",
            firearm_type=FirearmType.HANDGUN, status=FirearmStatus.OWNED,
            manufacture_date_precision=DatePrecision.UNKNOWN,
            obtained_date_precision=DatePrecision.UNKNOWN,
            purchase_price=None, purchase_currency=None, notes=None,
        )
        db = self.FakeDatabase(firearm=firearm)
        response = asyncio.run(firearm_update(
            firearm.id,
            FirearmUpdateRequest(
                model="Mete SFT",
                firearm_type=FirearmType.HANDGUN,
                status=FirearmStatus.OWNED,
                included_accessories=[{"name": "Hard case", "quantity": 1}],
            ),
            current_user=SimpleNamespace(id=owner_id),
            db=db,
        ))

        accessory = next(record for record in db.added if isinstance(record, Accessory))
        self.assertTrue(response["success"])
        self.assertFalse(response["changed"])
        self.assertEqual(response["accessories_added"], 1)
        self.assertEqual(accessory.owner_id, owner_id)
        self.assertEqual(accessory.included_with_firearm_id, firearm.id)
        self.assertEqual(db.commits, 1)

    def test_firearm_create_rolls_back_parent_when_accessory_commit_fails(self):
        from app.api.firearms import FirearmCreateRequest, firearm_create
        from app.models.firearm import FirearmType

        db = self.FakeDatabase(fail_commit=True)
        with self.assertRaisesRegex(RuntimeError, "synthetic commit failure"):
            asyncio.run(firearm_create(
                FirearmCreateRequest(
                    model="Test firearm",
                    firearm_type=FirearmType.HANDGUN,
                    included_accessories=[{"name": "Magazine", "quantity": 1}],
                ),
                current_user=SimpleNamespace(id=uuid4()),
                db=db,
            ))
        self.assertTrue(db.rolled_back)

    def test_invalid_included_accessory_manufacturer_rejects_entire_creation(self):
        from app.api.firearms import FirearmCreateRequest, firearm_create
        from app.models.firearm import FirearmType

        db = self.FakeDatabase()
        response = asyncio.run(firearm_create(
            FirearmCreateRequest(
                model="Test firearm",
                firearm_type=FirearmType.RIFLE,
                included_accessories=[{
                    "name": "Optic",
                    "manufacturer_id": uuid4(),
                    "model": "Red dot",
                }],
            ),
            current_user=SimpleNamespace(id=uuid4()),
            db=db,
        ))
        self.assertFalse(response["success"])
        self.assertIn("manufacturer is invalid", response["error"])
        self.assertEqual(db.added, [])
        self.assertEqual(db.commits, 0)

    def test_same_accessory_name_can_represent_distinct_models(self):
        from app.api.firearms import FirearmCreateRequest, firearm_create
        from app.models.accessory import Accessory
        from app.models.firearm import FirearmType

        db = self.FakeDatabase()
        response = asyncio.run(firearm_create(
            FirearmCreateRequest(
                model="Test rifle",
                firearm_type=FirearmType.RIFLE,
                included_accessories=[
                    {"name": "Magazine", "model": "18-round", "quantity": 1},
                    {"name": "Magazine", "model": "18+1-round", "quantity": 1},
                ],
            ),
            current_user=SimpleNamespace(id=uuid4()),
            db=db,
        ))
        accessories = [record for record in db.added if isinstance(record, Accessory)]
        self.assertTrue(response["success"])
        self.assertEqual([item.model for item in accessories], ["18-round", "18+1-round"])

    def test_templates_keep_acquisition_separate_from_current_status(self):
        accessory_form = (ROOT / "app/templates/accessories/new.html").read_text()
        self.assertIn("Current Status", accessory_form)
        self.assertIn("Included with firearm (optional)", accessory_form)
        self.assertIn("It does not mark it as installed", accessory_form)
        firearm_form = (ROOT / "app/templates/firearms/new.html").read_text()
        self.assertIn("Accessories included with this firearm", firearm_form)
        firearm_detail = (ROOT / "app/templates/firearms/detail.html").read_text()
        self.assertIn("Included &amp; Installed Accessories", firearm_detail)
        accessory_detail = (ROOT / "app/templates/accessories/detail.html").read_text()
        self.assertIn('class="firearm-view-link"', accessory_detail)
        self.assertIn("accessory.firearm and accessory.included_with_firearm", accessory_detail)

    def test_accessory_and_firearm_templates_parse(self):
        environment = Environment()
        for relative in (
            "app/templates/accessories/new.html",
            "app/templates/accessories/edit.html",
            "app/templates/accessories/detail.html",
            "app/templates/accessories/list.html",
            "app/templates/shared/accessory_detail.html",
            "app/templates/firearms/new.html",
            "app/templates/firearms/edit.html",
            "app/templates/firearms/detail.html",
        ):
            environment.parse((ROOT / relative).read_text())

    def test_model_relationships_disambiguate_current_and_included_firearm(self):
        from sqlalchemy.orm import configure_mappers

        import app.models  # noqa: F401

        configure_mappers()
        from app.models.accessory import Accessory

        self.assertEqual(list(Accessory.firearm.property.local_columns)[0].name, "firearm_id")
        self.assertEqual(
            list(Accessory.included_with_firearm.property.local_columns)[0].name,
            "included_with_firearm_id",
        )


if __name__ == "__main__":
    unittest.main()
