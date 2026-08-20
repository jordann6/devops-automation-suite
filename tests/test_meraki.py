"""Unit tests for the Meraki client. No network: urlopen is monkeypatched."""

import io
import json
import sys
import unittest
from unittest import mock

sys.path.insert(0, __file__.rsplit("/tests/", 1)[0])

from cli_tool import meraki  # noqa: E402


def _fake_response(payload):
    body = json.dumps(payload).encode("utf-8")
    resp = mock.MagicMock()
    resp.read.return_value = body
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    return resp


class MerakiClientTests(unittest.TestCase):
    def setUp(self):
        self.client = meraki.MerakiClient(api_key="test-key")

    def test_requires_key(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(meraki.MerakiError):
                meraki.MerakiClient()

    def test_base_url_default(self):
        self.assertEqual(self.client.base_url, meraki.DEFAULT_BASE_URL)

    def test_organizations_parses_json(self):
        with mock.patch(
            "urllib.request.urlopen",
            return_value=_fake_response([{"id": "1", "name": "Acme"}]),
        ):
            orgs = self.client.organizations()
        self.assertEqual(orgs[0]["name"], "Acme")

    def test_devices_hits_expected_path(self):
        captured = {}

        def fake_urlopen(req, timeout=0):
            captured["url"] = req.full_url
            captured["key"] = req.get_header("X-cisco-meraki-api-key")
            return _fake_response([{"serial": "Q2XX", "model": "MX64"}])

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            devs = self.client.devices("org-99")

        self.assertIn("/organizations/org-99/devices", captured["url"])
        self.assertEqual(captured["key"], "test-key")
        self.assertEqual(devs[0]["model"], "MX64")

    def test_http_error_becomes_meraki_error(self):
        import urllib.error

        err = urllib.error.HTTPError("u", 401, "Unauthorized", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(meraki.MerakiError):
                self.client.organizations()

    def test_export_json_writes_file(self):
        import tempfile
        import os

        with mock.patch(
            "urllib.request.urlopen",
            return_value=_fake_response([{"serial": "Q2XX", "model": "MX64"}]),
        ):
            with tempfile.TemporaryDirectory() as d:
                out = os.path.join(d, "inv.json")
                args = mock.MagicMock(org_id="org-1", format="json", out=out)
                meraki.cmd_export(self.client, args)
                with open(out) as fh:
                    data = json.load(fh)
        self.assertEqual(data[0]["serial"], "Q2XX")


if __name__ == "__main__":
    unittest.main()
