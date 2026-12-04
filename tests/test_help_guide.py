"""Rendering and authorization-declaration checks for the signed-in help guide."""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest

from jinja2 import ChoiceLoader, DictLoader, Environment, FileSystemLoader


ROOT = Path(__file__).resolve().parents[1]


class HelpGuideTests(unittest.TestCase):
    def setUp(self):
        self.env = Environment(
            loader=ChoiceLoader([
                DictLoader({"base.html": "{% block content %}{% endblock %}"}),
                FileSystemLoader(ROOT / "app/templates"),
            ]),
            autoescape=True,
        )
        self.env.globals["url_for"] = (
            lambda endpoint, **values: "/static/" + values["path"].lstrip("/")
        )
        self.context = {
            "app_name": "Armory Ledger",
            "app_version": "0.1.7",
            "current_user": SimpleNamespace(display_name="Al Capone"),
        }

    def test_guide_covers_primary_tasks_with_screenshot_examples(self):
        html = self.env.get_template("help.html").render(**self.context, is_admin=False)

        for title in (
            "Dashboard", "Add and review a firearm", "Track ammunition by lot",
            "Record a shooting activity", "Keep accessories with their details",
            "Share selected sections", "Send a transfer request", "Make the interface yours",
        ):
            with self.subTest(section=title):
                self.assertIn(title, html)

        for image in (
            "dashboard.png", "firearms.png", "ammunition.png",
            "shooting-log.png", "accessories.png", "sharing.png", "settings.png",
            "transfers.png",
        ):
            with self.subTest(image=image):
                self.assertIn(f"/static/img/help-guide/{image}?v=0.1.7", html)
                self.assertTrue((ROOT / "app/static/img/help-guide" / image).is_file())

        self.assertIn("fictional demonstration records for Al Capone", html)
        self.assertIn('href="/firearms/new"', html)
        self.assertIn('href="/ammunition/new"', html)
        self.assertIn('href="/range/new"', html)
        self.assertIn('href="/accessories/new"', html)
        self.assertIn('href="/transfers/new"', html)
        self.assertNotIn("Installation administration", html)

    def test_admin_guidance_is_conditional(self):
        html = self.env.get_template("help.html").render(**self.context, is_admin=True)
        self.assertIn("Installation administration", html)
        self.assertIn('href="/admin"', html)
        self.assertIn("do not provide a way to browse another user's inventory", html)

    def test_route_requires_authenticated_user_and_navigation_exposes_guide(self):
        source = (ROOT / "app/api/help.py").read_text()
        tree = ast.parse(source)
        route_paths = {
            ast.literal_eval(decorator.args[0])
            for node in tree.body if isinstance(node, ast.FunctionDef)
            for decorator in node.decorator_list if isinstance(decorator, ast.Call)
            and isinstance(decorator.func, ast.Attribute)
            and decorator.func.attr == "get"
        }
        self.assertIn("/help", route_paths)

        handler = next(node for node in tree.body
                       if isinstance(node, ast.FunctionDef) and node.name == "help_guide")
        current_user = next(index for index, arg in enumerate(handler.args.args)
                            if arg.arg == "current_user")
        default_offset = current_user - (len(handler.args.args) - len(handler.args.defaults))
        self.assertGreaterEqual(default_offset, 0)
        dependency = handler.args.defaults[default_offset]
        self.assertIsInstance(dependency, ast.Call)
        self.assertEqual(ast.unparse(dependency), "Depends(get_current_user)")
        self.assertIn('session_user.get("is_admin") is True', source)
        self.assertIn("and current_user.is_admin", source)

        base = (ROOT / "app/templates/base.html").read_text()
        self.assertGreaterEqual(base.count('href="/help"'), 3)

    def test_tour_launch_is_read_only_and_stays_out_of_admin_and_shared_details(self):
        html = self.env.get_template("help.html").render(**self.context, is_admin=False)
        self.assertIn('href="/dashboard?tour=1&amp;tour_step=0"', html)
        self.assertIn("uses your current sign-in", html)
        self.assertIn("Shared sections follow your existing access", html)
        self.assertIn("admin pages are not included", html)

        script = (ROOT / "app/static/js/guided-tour.js").read_text()
        self.assertNotIn("/admin", script)
        self.assertNotIn("/sharing", script)
        self.assertNotIn("/shared/", script)
        self.assertNotIn("fetch(", script)
        self.assertNotIn("XMLHttpRequest", script)
        self.assertIn(r'window.location.pathname.replace(/\/+$/, "")', script)
        for path in ("/dashboard", "/firearms", "/ammunition", "/accessories", "/range"):
            with self.subTest(path=path):
                self.assertIn(f'path: "{path}"', script)
        for selector in (
            '.inventory-toolbar a[href="/firearms/new"]',
            '.inventory-toolbar a[href="/ammunition/new"]',
            '.inventory-toolbar a[href="/accessories/new"]',
            '.inventory-toolbar a[href="/range/new"]',
        ):
            with self.subTest(selector=selector):
                self.assertIn(f"selector: '{selector}'", script)

    def test_tour_list_routes_use_normal_sharing_authorization(self):
        route_specs = (
            ("app/api/firearms.py", "firearm_list"),
            ("app/api/ammunition.py", "ammunition_list"),
            ("app/api/accessories.py", "accessory_list"),
            ("app/api/range.py", "range_list"),
        )
        for relative_path, handler_name in route_specs:
            with self.subTest(handler=handler_name):
                tree = ast.parse((ROOT / relative_path).read_text())
                handler = next(
                    node for node in tree.body
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and node.name == handler_name
                )
                self.assertTrue(any(
                    isinstance(default, ast.Call)
                    and ast.unparse(default) == "Depends(get_current_user)"
                    for default in handler.args.defaults
                ))
                source = ast.unparse(handler)
                self.assertNotIn("query_params.get('tour')", source)
                share_call = next(
                    node for node in ast.walk(handler)
                    if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "accessible_shares"
                )
                self.assertIn("recipient_id=current_user.id", ast.unparse(share_call))

        for relative_path in (
            "app/templates/firearms/list.html",
            "app/templates/ammunition/list.html",
            "app/templates/accessories/list.html",
            "app/templates/range/list.html",
        ):
            template = (ROOT / relative_path).read_text()
            with self.subTest(template=relative_path):
                self.assertIn('<details class="shared-inventory-owner">', template)
                self.assertNotIn('<details open', template)


if __name__ == "__main__":
    unittest.main()
