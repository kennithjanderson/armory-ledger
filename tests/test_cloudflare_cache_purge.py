import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.purge_cloudflare_static_cache import purge_static_prefix


ZONE_ID = "a" * 32
TOKEN = "synthetic-token-for-tests"
HOST = "armory-dev.example.test"


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return b'{"success":true,"errors":[]}'


class CloudflareCachePurgeTests(unittest.TestCase):
    def config_path(self, directory, *, zone_id=ZONE_ID, token=TOKEN, host=HOST):
        path = Path(directory) / "cache-purge.toml"
        path.write_text(
            f'zone_id = "{zone_id}"\n'
            f'api_token = "{token}"\n'
            f'public_host = "{host}"\n'
        )
        return path

    @patch("tools.purge_cloudflare_static_cache.urlopen", return_value=FakeResponse())
    def test_purges_only_the_installations_static_prefix(self, mocked_urlopen):
        with tempfile.TemporaryDirectory() as directory:
            path = self.config_path(directory)
            output = io.StringIO()
            with patch("sys.stdout", output):
                purge_static_prefix(path)

        request = mocked_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, f"https://api.cloudflare.com/client/v4/zones/{ZONE_ID}/purge_cache")
        self.assertEqual(request.method, "POST")
        self.assertEqual(request.get_header("Authorization"), f"Bearer {TOKEN}")
        payload = json.loads(request.data)
        self.assertEqual(payload, {"prefixes": [f"{HOST}/static/"]})
        self.assertNotIn("purge_everything", payload)
        self.assertNotIn(TOKEN, output.getvalue())

    @patch("tools.purge_cloudflare_static_cache.urlopen")
    def test_rejects_invalid_or_broad_host_values_before_api_call(self, mocked_urlopen):
        with tempfile.TemporaryDirectory() as directory:
            path = self.config_path(directory, host="https://example.test/static/")
            with self.assertRaisesRegex(ValueError, "hostname"):
                purge_static_prefix(path)
        mocked_urlopen.assert_not_called()

    @patch("tools.purge_cloudflare_static_cache.urlopen")
    def test_rejects_invalid_zone_id_before_api_call(self, mocked_urlopen):
        with tempfile.TemporaryDirectory() as directory:
            path = self.config_path(directory, zone_id="not-a-zone")
            with self.assertRaisesRegex(ValueError, "zone_id"):
                purge_static_prefix(path)
        mocked_urlopen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
