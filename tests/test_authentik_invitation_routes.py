"""Static route-boundary checks that do not import or start the application."""

import ast
import unittest
from pathlib import Path


ADMIN_SOURCE = Path(__file__).parents[1] / "app" / "api" / "admin.py"


class AuthentikInvitationRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse(ADMIN_SOURCE.read_text(encoding="utf-8"))
        cls.functions = {
            node.name: node for node in cls.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        cls.router = next(
            node.value for node in cls.tree.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "router" for target in node.targets)
        )

    def test_admin_router_has_server_side_admin_dependency(self):
        keywords = {keyword.arg: keyword.value for keyword in self.router.keywords}
        dependencies = keywords["dependencies"]
        self.assertTrue(any(
            isinstance(item, ast.Call)
            and isinstance(item.func, ast.Name)
            and item.func.id == "Depends"
            and ast.unparse(item.args[0]) == "require_admin"
            for item in dependencies.elts
        ))

    def test_invitation_mutation_requires_csrf(self):
        self.assert_csrf("authentik_invitation_create")

    def assert_csrf(self, function_name):
        function = self.functions[function_name]
        route = function.decorator_list[0]
        self.assertIsInstance(route, ast.Call)
        self.assertIn(ast.unparse(route.func), {"router.post", "router.put"})
        dependency_kw = next(item.value for item in route.keywords if item.arg == "dependencies")
        self.assertTrue(any(
            isinstance(item, ast.Call)
            and ast.unparse(item.func) == "Depends"
            and ast.unparse(item.args[0]) == "require_csrf"
            for item in dependency_kw.elts
        ))

    def test_plugin_settings_and_invitation_routes_are_present_without_inventory_routes(self):
        routes = {
            ast.unparse(node.decorator_list[0].args[0])
            for node in self.functions.values()
            if node.decorator_list and isinstance(node.decorator_list[0], ast.Call)
            and ast.unparse(node.decorator_list[0].func) in {"router.get", "router.post"}
        }
        self.assertIn("'/plugins'", routes)
        self.assertIn("'/plugins/authentik/settings'", routes)
        self.assertIn("'/invitations'", routes)
        self.assertFalse(any("inventory" in route or "firearms" in route for route in routes))
        self.assert_csrf("authentik_plugin_settings_save")


if __name__ == "__main__":
    unittest.main()
