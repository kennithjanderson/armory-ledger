import json
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID

import httpx
from cryptography.fernet import Fernet

from app.models.notification import SystemSetting
from app.services.authentik_invitation_service import (
    AuthentikInvitationError,
    public_authentik_settings,
    save_authentik_settings,
    send_authentik_invitation,
)


FLOW_ID = "44a9b185-3f8d-41e4-b1ce-4c34050e1353"


class FakeDB:
    def __init__(self):
        self.settings = {}
        self.commits = 0

    def get(self, model, key):
        self.assert_model(model)
        return self.settings.get(key)

    def add(self, row):
        self.settings[row.key] = row

    def commit(self):
        self.commits += 1

    @staticmethod
    def assert_model(model):
        if model is not SystemSetting:
            raise AssertionError(f"Unexpected model queried: {model}")


def configured_db(secret_key=None):
    db = FakeDB()
    secret_key = secret_key or Fernet.generate_key().decode()
    save_authentik_settings(db, {
        "api_url": "https://identity.example.test",
        "flow_uuid": FLOW_ID,
        "api_token": "test-secret-token",
    }, secret_key)
    return db, secret_key


class AuthentikInvitationServiceTests(unittest.TestCase):
    def test_settings_are_optional_and_token_is_encrypted_and_never_returned(self):
        db = FakeDB()
        key = Fernet.generate_key().decode()
        self.assertFalse(public_authentik_settings(db, key)["configured"])

        saved = save_authentik_settings(db, {
            "api_url": "https://identity.example.test/",
            "flow_uuid": FLOW_ID,
            "api_token": "test-secret-token",
        }, key)
        row = db.settings["plugin:authentik_invitation"]
        self.assertNotIn("test-secret-token", row.value["token_encrypted"])
        self.assertEqual(Fernet(key.encode()).decrypt(row.value["token_encrypted"].encode()).decode(), "test-secret-token")
        self.assertTrue(saved["configured"])
        self.assertTrue(saved["token_usable"])
        self.assertNotIn("api_token", saved)
        self.assertNotIn("token_encrypted", saved)

    def test_empty_token_preserves_saved_value_and_explicit_clear_removes_it(self):
        db, key = configured_db()
        stored = db.settings["plugin:authentik_invitation"].value["token_encrypted"]
        save_authentik_settings(db, {
            "api_url": "https://identity.example.test",
            "flow_uuid": FLOW_ID,
            "api_token": "",
            "clear_api_token": False,
        }, key)
        self.assertEqual(db.settings["plugin:authentik_invitation"].value["token_encrypted"], stored)
        cleared = save_authentik_settings(db, {
            "api_url": "https://identity.example.test",
            "flow_uuid": FLOW_ID,
            "api_token": "",
            "clear_api_token": True,
        }, key)
        self.assertFalse(cleared["token_set"])
        self.assertFalse(cleared["configured"])

    def test_token_requires_application_encryption_key_and_valid_configuration(self):
        db = FakeDB()
        with self.assertRaisesRegex(ValueError, "ARMORY_SECRET_KEY"):
            save_authentik_settings(db, {
                "api_url": "https://identity.example.test",
                "flow_uuid": FLOW_ID,
                "api_token": "secret",
            }, None)
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            save_authentik_settings(db, {"api_url": "http://identity.example.test"}, "")
        with self.assertRaisesRegex(ValueError, "flow UUID"):
            save_authentik_settings(db, {"flow_uuid": "registration"}, "")

    def test_token_with_wrong_encryption_key_disables_plugin_fail_closed(self):
        db, _ = configured_db()
        wrong_key = Fernet.generate_key().decode()
        public = public_authentik_settings(db, wrong_key)
        self.assertTrue(public["token_set"])
        self.assertFalse(public["token_usable"])
        self.assertFalse(public["configured"])

    def test_creates_single_use_email_prefilled_invite_then_sends_via_authentik(self):
        db, key = configured_db()
        invite_id = "b0902f59-68bb-4626-8f8e-f03c97673475"
        requests = []
        client_options = []

        def handler(request):
            requests.append(request)
            if request.url.path.endswith("/invitations/"):
                return httpx.Response(201, json={"pk": invite_id})
            return httpx.Response(204)

        def client_factory(**kwargs):
            client_options.append(kwargs.copy())
            return httpx.Client(transport=httpx.MockTransport(handler), **kwargs)

        result = send_authentik_invitation(
            db, "  new.user@example.org  ", key, client_factory=client_factory,
        )

        self.assertIsNone(result)
        self.assertEqual(len(requests), 2)
        self.assertEqual(requests[0].method, "POST")
        self.assertEqual(requests[0].url.path, "/api/v3/stages/invitation/invitations/")
        self.assertEqual(requests[1].url.path, f"/api/v3/stages/invitation/invitations/{invite_id}/send_email/")
        self.assertTrue(all(request.headers["authorization"] == "Bearer test-secret-token" for request in requests))
        invite = json.loads(requests[0].content)
        self.assertEqual(invite["flow"], FLOW_ID)
        self.assertTrue(invite["single_use"])
        self.assertEqual(invite["fixed_data"], {"email": "new.user@example.org"})
        self.assertEqual(UUID(invite["name"].removeprefix("armory-ledger-")).version, 4)
        expires = datetime.fromisoformat(invite["expires"])
        self.assertEqual(expires.tzinfo, timezone.utc)
        self.assertAlmostEqual(
            expires.timestamp(),
            (datetime.now(timezone.utc) + timedelta(days=7)).timestamp(),
            delta=5,
        )
        self.assertEqual(json.loads(requests[1].content), {"email_addresses": ["new.user@example.org"]})
        self.assertEqual(client_options, [{"timeout": 10.0, "follow_redirects": False}])

    def test_unconfigured_or_invalid_recipient_fails_before_network_call(self):
        db = FakeDB()
        key = Fernet.generate_key().decode()

        def unexpected_client(**_kwargs):
            self.fail("network client must not be created")

        with self.assertRaisesRegex(AuthentikInvitationError, "not fully configured"):
            send_authentik_invitation(db, "a@example.org", key, client_factory=unexpected_client)
        db, key = configured_db(key)
        with self.assertRaisesRegex(AuthentikInvitationError, "valid email"):
            send_authentik_invitation(db, "not-an-email", key, client_factory=unexpected_client)

    def test_creation_failure_does_not_send_email_or_disclose_provider_body(self):
        db, key = configured_db()
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(403, text="private provider diagnostics and token-like content")

        def client_factory(**kwargs):
            return httpx.Client(transport=httpx.MockTransport(handler), **kwargs)

        with self.assertRaises(AuthentikInvitationError) as raised:
            send_authentik_invitation(db, "a@example.org", key, client_factory=client_factory)
        self.assertEqual(len(requests), 1)
        self.assertNotIn("private provider diagnostics", str(raised.exception))
        self.assertNotIn("test-secret-token", str(raised.exception))

    def test_email_failure_reports_that_invite_exists_without_retrying_create(self):
        db, key = configured_db()
        invite_id = "b0902f59-68bb-4626-8f8e-f03c97673475"
        requests = []

        def handler(request):
            requests.append(request)
            if request.url.path.endswith("/invitations/"):
                return httpx.Response(201, json={"pk": invite_id})
            return httpx.Response(502, text="private mail relay details")

        def client_factory(**kwargs):
            return httpx.Client(transport=httpx.MockTransport(handler), **kwargs)

        with self.assertRaisesRegex(AuthentikInvitationError, "created the invitation") as raised:
            send_authentik_invitation(db, "a@example.org", key, client_factory=client_factory)
        self.assertEqual(len(requests), 2)
        self.assertNotIn("private mail relay details", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
