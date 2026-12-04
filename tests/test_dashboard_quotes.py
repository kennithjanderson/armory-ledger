"""Synthetic tests for global dashboard quotes; never connect to app databases."""
import asyncio
import importlib.util
from pathlib import Path
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from httpx import ASGITransport, AsyncClient
from jinja2 import ChoiceLoader, DictLoader, Environment, FileSystemLoader
from sqlalchemy import create_engine, select, text
from sqlalchemy.pool import StaticPool
from alembic.migration import MigrationContext
from alembic.operations import Operations

import test_range_service as fixtures
from app.models.dashboard_quote import DashboardQuote
from app.schemas.dashboard_quote import DashboardQuoteRequest, DashboardQuotePreferenceRequest
from app.services.dashboard_quote_service import (
    active_dashboard_quotes,
    delete_dashboard_quote,
    quote_projection,
    save_dashboard_quote,
)


ROOT = Path(__file__).resolve().parents[1]
MIGRATION_PATH = ROOT / "migrations/versions/c3d91a6f2e40_dashboard_quotes.py"


def load_migration():
    spec = importlib.util.spec_from_file_location("dashboard_quotes_migration", MIGRATION_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DashboardQuoteServiceTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.RangeServiceTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.db = self.f.db

    def test_validation_trims_text_and_normalizes_missing_attribution(self):
        payload = DashboardQuoteRequest(
            quote="  Liberty is preserved.  ", author="  ", date="  Circa 1609  ",
        )
        self.assertEqual(payload.quote, "Liberty is preserved.")
        self.assertIsNone(payload.author)
        self.assertEqual(payload.date, "Circa 1609")
        for value in ["", "   "]:
            with self.assertRaises(ValueError):
                DashboardQuoteRequest(quote=value)
        with self.assertRaises(ValueError):
            DashboardQuoteRequest(quote="x" * 2001)
        with self.assertRaises(ValueError):
            DashboardQuotePreferenceRequest(preference="sometimes")

    def test_create_edit_disable_active_projection_and_delete(self):
        quote = save_dashboard_quote(
            self.db,
            DashboardQuoteRequest(quote="Original", author="Author", date="1776"),
            self.f.owner.id,
        )
        self.assertEqual(quote.created_by_user_id, self.f.owner.id)
        self.assertEqual(quote.updated_by_user_id, self.f.owner.id)
        self.assertEqual(len(active_dashboard_quotes(self.db)), 1)

        quote = save_dashboard_quote(
            self.db,
            DashboardQuoteRequest(quote="Edited", author=None, date=None, is_active=False),
            self.f.other.id,
            quote,
        )
        self.assertEqual(quote.updated_by_user_id, self.f.other.id)
        self.assertEqual(active_dashboard_quotes(self.db), [])

        quote = save_dashboard_quote(
            self.db,
            DashboardQuoteRequest(quote="<script>plain text</script>", is_active=True),
            self.f.owner.id,
            quote,
        )
        self.assertEqual(set(quote_projection(quote)), {"id", "quote", "author", "date"})
        self.assertEqual(quote_projection(quote)["author"], None)
        self.assertEqual(quote_projection(quote)["date"], None)
        delete_dashboard_quote(self.db, quote)
        self.assertEqual(self.db.scalars(select(DashboardQuote)).all(), [])

    def test_user_quote_preference_is_account_scoped(self):
        self.f.owner.dashboard_quote_preference = "disabled"
        self.db.commit()
        self.db.refresh(self.f.owner)
        self.db.refresh(self.f.other)
        self.assertEqual(self.f.owner.dashboard_quote_preference, "disabled")
        self.assertEqual(self.f.other.dashboard_quote_preference, "automatic")


class DashboardQuoteMigrationTests(unittest.TestCase):
    def test_revision_chain_seeds_once_and_preserves_existing_edits(self):
        migration = load_migration()
        self.assertEqual(migration.revision, "c3d91a6f2e40")
        self.assertEqual(migration.down_revision, "b784130f7a7f")
        engine = create_engine("sqlite+pysqlite:///:memory:")
        self.addCleanup(engine.dispose)
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE users (id UUID PRIMARY KEY)"))
            with patch.object(migration, "op", Operations(MigrationContext.configure(connection))):
                migration.upgrade()
                seeded_rows = connection.execute(text("SELECT id, quote FROM dashboard_quotes ORDER BY id")).all()
                self.assertEqual(len(seeded_rows), 9, seeded_rows)
                seeded = UUID(migration.INITIAL_QUOTES[0][0])
                connection.execute(text(
                    "UPDATE dashboard_quotes SET quote='Administrator edit', is_active=0 WHERE id=:id"
                ), {"id": seeded.hex})
                migration.seed_initial_quotes(connection)
                self.assertEqual(connection.execute(text("SELECT count(*) FROM dashboard_quotes")).scalar_one(), 9)
                self.assertEqual(connection.execute(text(
                    "SELECT quote || ':' || is_active FROM dashboard_quotes WHERE id=:id"
                ), {"id": seeded.hex}).scalar_one(), "Administrator edit:0")
                with self.assertRaisesRegex(RuntimeError, "quotations exist"):
                    migration.downgrade()
                connection.execute(text("DELETE FROM dashboard_quotes"))
                migration.downgrade()
            self.assertNotIn("dashboard_quotes", __import__("sqlalchemy").inspect(connection).get_table_names())
            columns = {column["name"] for column in __import__("sqlalchemy").inspect(connection).get_columns("users")}
            self.assertEqual(columns, {"id"})

    def test_seed_is_not_called_by_application_startup(self):
        source = (ROOT / "app/main.py").read_text()
        self.assertNotIn("seed_initial_quotes", source)


class DashboardQuoteRouteTests(unittest.TestCase):
    def setUp(self):
        class ThreadSafeRangeFixtures(fixtures.RangeServiceTests):
            def make_engine(self):
                return create_engine(
                    "sqlite+pysqlite:///:memory:",
                    connect_args={"check_same_thread": False},
                    poolclass=StaticPool,
                )

        self.f = ThreadSafeRangeFixtures()
        self.f.setUp()
        DashboardQuote.__table__.create(self.f.db.connection(), checkfirst=True)
        self.addCleanup(self.f.doCleanups)
        self.admin_enabled = True
        self.current_user = self.f.owner

        config = ModuleType("app.core.config")
        config.settings = SimpleNamespace(
            app_name="Test", app_version="test", database_url="sqlite+pysqlite:///:memory:",
        )
        rendering = ModuleType("app.main_templates")
        rendering.templates = SimpleNamespace(TemplateResponse=lambda **kwargs: HTMLResponse("admin quote page"))
        with patch.dict("sys.modules", {"app.core.config": config, "app.main_templates": rendering}):
            spec = importlib.util.spec_from_file_location("dashboard_quote_admin_router", ROOT / "app/api/admin.py")
            self.admin_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.admin_module)

        from app.api.dashboard_quotes import router as user_router
        from app.core.dependencies import get_current_user, get_db, require_admin
        self.user_router = user_router
        self.get_current_user = get_current_user
        self.get_db = get_db
        self.require_admin = require_admin
        self.app = FastAPI()
        self.app.include_router(self.admin_module.router)
        self.app.include_router(self.user_router)

        def db_override():
            yield self.f.db

        def admin_override():
            if not self.admin_enabled:
                raise HTTPException(403, "Armory Admin access required.")
            return self.f.owner

        def user_override():
            if self.current_user is None:
                raise HTTPException(401, "Authentication required.")
            return self.current_user

        self.app.dependency_overrides[self.get_db] = db_override
        self.app.dependency_overrides[self.admin_module.get_db] = db_override
        # The admin module is loaded under an isolated import name; override
        # the exact dependency object captured by that router.
        self.app.dependency_overrides[self.admin_module.require_admin] = admin_override
        self.app.dependency_overrides[self.require_admin] = admin_override
        self.app.dependency_overrides[self.get_current_user] = user_override

        @self.app.middleware("http")
        async def session(request, call_next):
            request.scope["session"] = {"csrf_token": "test-token"}
            return await call_next(request)

    def request(self, method, path, payload=None, csrf=True):
        async def run():
            async with AsyncClient(transport=ASGITransport(app=self.app), base_url="https://test.invalid") as client:
                headers = {"X-CSRF-Token": "test-token"} if csrf else {}
                return await client.request(method, path, json=payload, headers=headers)
        return asyncio.run(run())

    def test_admin_crud_csrf_and_non_admin_restriction(self):
        self.admin_enabled = False
        blocked = self.request("POST", "/admin/quotes", {"quote": "Denied"})
        self.assertEqual(blocked.status_code, 403)
        self.admin_enabled = True
        no_csrf = self.request("POST", "/admin/quotes", {"quote": "Denied"}, csrf=False)
        self.assertEqual(no_csrf.status_code, 403)

        invalid = self.request("POST", "/admin/quotes", {"quote": "   "})
        self.assertEqual(invalid.status_code, 422)
        created = self.request("POST", "/admin/quotes", {
            "quote": "A recorded quotation", "author": "", "date": "", "is_active": True,
        })
        self.assertEqual(created.status_code, 201, created.text)
        quote_id = created.json()["id"]
        row = self.f.db.get(DashboardQuote, UUID(quote_id))
        self.assertIsNone(row.author)
        self.assertIsNone(row.quote_date)

        self.current_user = self.f.other
        self.assertEqual(self.request("GET", "/api/dashboard/quotes").json(), {
            "quotes": [{"id": quote_id, "quote": "A recorded quotation", "author": None, "date": None}],
        })
        self.assertEqual(self.request("PUT", "/api/settings/dashboard-quotes", {"preference": "page_load"}).status_code, 200)
        self.f.db.refresh(self.f.other)
        self.f.db.refresh(self.f.owner)
        self.assertEqual(self.f.other.dashboard_quote_preference, "page_load")
        self.assertEqual(self.f.owner.dashboard_quote_preference, "automatic")

        disabled = self.request("PUT", f"/admin/quotes/{quote_id}", {
            "quote": "A recorded quotation", "is_active": False,
        })
        self.assertEqual(disabled.status_code, 200)
        self.assertEqual(self.request("GET", "/api/dashboard/quotes").json(), {"quotes": []})
        self.assertEqual(self.request("DELETE", f"/admin/quotes/{quote_id}", {"confirmation": "no"}).status_code, 422)
        removed = self.request("DELETE", f"/admin/quotes/{quote_id}", {"confirmation": "DELETE QUOTE"})
        self.assertEqual(removed.status_code, 200)
        self.assertIsNone(self.f.db.get(DashboardQuote, UUID(quote_id)))

    def test_template_text_and_unknown_fallbacks_are_escaped(self):
        env = Environment(
            loader=ChoiceLoader([
                DictLoader({"base.html": "{% block content %}{% endblock %}"}),
                FileSystemLoader(ROOT / "app/templates"),
            ]),
            autoescape=True,
        )
        request = SimpleNamespace(url=SimpleNamespace(path="/admin/quotes"))
        common = {
            "app_name": "Armory Ledger", "app_version": "0.1.7", "request": request,
            "csrf_token": "token", "url_for": lambda endpoint, path: path,
        }
        quote = SimpleNamespace(id="quote-id", quote="<script>alert(1)</script>", author=None,
                                quote_date=None, is_active=True)
        html = env.get_template("admin/quotes/list.html").render(**common, quotes=[quote])
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn(">Unknown</td>", html)
        self.assertIn("/admin/quotes/new", html)
        self.assertIn("Dashboard Quotes", html)

        form_html = env.get_template("admin/quotes/form.html").render(**common, quote=quote)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", form_html)
        self.assertIn("— Unknown, Unknown", form_html)


if __name__ == "__main__":
    unittest.main()
