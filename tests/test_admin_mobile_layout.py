from pathlib import Path
from types import SimpleNamespace
import unittest
from datetime import datetime, timezone

from jinja2 import ChoiceLoader, DictLoader, Environment, FileSystemLoader


ROOT = Path(__file__).resolve().parents[1]


class AdminMobileLayoutTests(unittest.TestCase):
    def setUp(self):
        self.env = Environment(
            loader=ChoiceLoader([
                DictLoader({"base.html": "{% block content %}{% endblock %}"}),
                FileSystemLoader(ROOT / "app/templates"),
            ]),
            autoescape=True,
        )
        self.env.filters["utc_display"] = lambda value: value
        self.request = SimpleNamespace(url=SimpleNamespace(path="/admin/users"))
        self.common = {
            "app_name": "Armory Ledger",
            "app_version": "0.1.7",
            "request": self.request,
            "csrf_token": "test-token",
            "url_for": lambda endpoint, path: path,
        }

    def render(self, template, **context):
        return self.env.get_template(template).render(**self.common, **context)

    def test_user_identity_details_are_disclosed_under_mobile_name(self):
        account = SimpleNamespace(
            display_name="Al Capone",
            email="al@example.test",
            id="00000000-0000-0000-0000-000000000001",
            created_at="2026-11-01 12:00 UTC",
            last_login_at="2026-11-29 12:00 UTC",
        )
        html = self.render(
            "admin/users.html", accounts=[account], utc_display=lambda value: value
        )

        self.assertIn('class="admin-table admin-table--users"', html)
        self.assertIn('<details class="admin-user-mobile">', html)
        self.assertIn("<summary>Al Capone</summary>", html)
        for field in ("Email", "User UUID", "First seen (UTC)", "Last login (UTC)"):
            self.assertIn(f"<dt>{field}</dt>", html)
        for value in (account.email, account.id, account.created_at, account.last_login_at):
            self.assertIn(value, html)
        self.assertIn("admin-table-scroll--user-cards", html)

    def test_reference_and_announcement_tables_have_mobile_card_labels(self):
        manufacturer = SimpleNamespace(
            id="mfg-id", name="Example Arms", legal_name=None,
            status=SimpleNamespace(value="unknown"), is_selectable=True,
        )
        caliber = SimpleNamespace(name="9mm", is_selectable=True)
        announcement = SimpleNamespace(
            title="Range closure", severity="warning", enabled=True,
            starts_at="2026-11-30 12:00 UTC", ends_at="2026-12-01 12:00 UTC",
            id="announcement-id",
        )

        manufacturer_html = self.render("admin/manufacturers.html", records=[manufacturer])
        caliber_html = self.render("admin/calibers.html", records=[caliber])
        announcement_html = self.render(
            "admin/announcements/list.html", announcements=[announcement],
            utc_display=lambda value: value,
        )

        for html in (manufacturer_html, caliber_html, announcement_html):
            self.assertIn("admin-table--mobile-cards", html)
            self.assertIn('data-label="', html)
        self.assertIn('data-label="Legal name"', manufacturer_html)
        self.assertIn('data-label="Selectable"', caliber_html)
        for label in ("Title", "Severity", "Enabled", "Start (UTC)", "End (UTC)", "Action"):
            self.assertIn(f'data-label="{label}"', announcement_html)

    def test_alias_and_audit_tables_use_labeled_cards(self):
        manufacturer = SimpleNamespace(id="mfg-id", name="Example Arms")
        caliber = SimpleNamespace(id="caliber-id", name="9mm")
        alias = SimpleNamespace(id="alias-id", alias="Example")
        event = SimpleNamespace(
            created_at=datetime(2026, 11, 30, tzinfo=timezone.utc),
            action="added", previous_alias=None, new_alias="Example",
            previous_name="Old name", new_name="New name",
        )
        manufacturer_html = self.render(
            "admin/manufacturer_aliases.html", manufacturer=manufacturer,
            aliases=[alias], changes=[(event, "Admin", "admin@example.test")],
            name_changes=[(event, "Admin", "admin@example.test")],
        )
        caliber_html = self.render(
            "admin/caliber_aliases.html", caliber=caliber,
            aliases=[alias], changes=[(event, "Admin", "admin@example.test")],
            name_changes=[(event, "Admin", "admin@example.test")],
        )

        for html in (manufacturer_html, caliber_html):
            self.assertGreaterEqual(html.count("admin-table--mobile-cards"), 3)
            self.assertIn('data-label="Alias"', html)
            self.assertIn('data-label="Administrator"', html)
            self.assertIn('data-label="Previous name"', html)

    def test_mobile_rules_remove_wide_table_minimum_for_card_views(self):
        css = (ROOT / "app/static/css/armory.css").read_text()
        base = (ROOT / "app/templates/base.html").read_text()
        self.assertIn("@media (max-width: 640px)", css)
        self.assertIn(".admin-table-scroll--card-list .admin-table--mobile-cards", css)
        self.assertIn("min-width: 0", css)
        self.assertIn(".admin-user-mobile summary:focus-visible", css)
        self.assertIn("/css/armory.css') }}?v={{ app_version }}", base)
        self.assertNotIn("admin-mobile1", base)


if __name__ == "__main__":
    unittest.main()
