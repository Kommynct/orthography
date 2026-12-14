import copy
import json
import unittest
from urllib.error import HTTPError

from pseudoletter_source import NODE, FILE, FILE_HASH, PRIOR, manifest, inspect

BASE = "https://api.osf.io/v2/nodes/" + NODE + "/"


class PseudoletterSourceTest(unittest.TestCase):
    def setUp(self):
        self.prior = json.loads(PRIOR.read_bytes())
        self.calls = []
        self.node = {"id": NODE, "attributes": {"public": True,
            "title": "Multimodal Letter-Sound Association Learning", "description": "Visual naming"},
            "relationships": {"bibliographic_contributors": {"links": {
                "related": {"href": BASE + "bibliographic_contributors/"}}}}}
        self.inventory = {"complete": True, "outcomes_read": False, "files": [
            {"public_file_id": FILE, "node": NODE, "extension": ".csv", "sha256": FILE_HASH, "size": 99}]}

    def fetch(self, url):
        self.calls.append(url)
        if url == BASE:
            return {"data": self.node}
        if url == BASE + "bibliographic_contributors/":
            return {"data": [{"embeds": {"users": {"data": {"attributes": {
                "full_name": "Felipe Pegado"}}}}}]}
        self.fail("unapproved endpoint " + url)

    def inventory_reader(self, node, fetch):
        self.assertEqual(node, NODE)
        return self.inventory

    def test_exact_pin(self):
        self.assertEqual(manifest(self.prior)["id"], FILE)
        invalid = copy.deepcopy(self.prior)
        invalid["protected_outcomes_read"] = True
        with self.assertRaises(ValueError):
            manifest(invalid)
        invalid = copy.deepcopy(self.prior)
        next(f for f in invalid["files"] if f["id"] == FILE)["sha256_versions"] = ["0" * 64]
        with self.assertRaises(ValueError):
            manifest(invalid)

    def test_casefold_exposure_stops_before_fetch(self):
        for term in ("Pegado", "PEGADO", "qFdUm", "FR5A9", "Bertolucci", "KDH2P"):
            for ledgers in ([term, ""], ["", term]):
                with self.subTest(ledgers=ledgers):
                    result = inspect(self.prior, ledgers, fetch=lambda _: self.fail("network"))
                    self.assertEqual(result["decision"], "possible_prior_exposure")
                    self.assertEqual(result["metadata_requests"], 0)

    def test_metadata_only_and_cache(self):
        result = inspect(self.prior, [], fetch=self.fetch, inventory_reader=self.inventory_reader)
        self.assertEqual(result["decision"], "review_public_task_methods")
        self.assertEqual(self.calls, [BASE, BASE + "bibliographic_contributors/"])
        self.assertTrue(result["indexed_file_verified"])
        self.assertFalse(result["choice_semantics_certified"])
        self.assertFalse(result["independent_qualified"])
        self.assertFalse(result["participant_payloads_downloaded"])

    def test_drift_and_partial_never_authorize(self):
        self.inventory["files"][0]["sha256"] = "0" * 64
        result = inspect(self.prior, [], fetch=self.fetch, inventory_reader=self.inventory_reader)
        self.assertEqual(result["decision"], "incomplete_or_drift_no_payload")
        self.assertFalse(result["indexed_file_verified"])
        self.inventory["files"][0]["sha256"] = FILE_HASH
        self.inventory["complete"] = False
        result = inspect(self.prior, [], fetch=self.fetch, inventory_reader=self.inventory_reader)
        self.assertEqual(result["decision"], "incomplete_or_drift_no_payload")

    def test_provider_denial(self):
        def deny(url):
            self.calls.append(url)
            raise HTTPError(url, 403, "denied", None, None)
        result = inspect(self.prior, [], fetch=deny, inventory_reader=lambda *_: self.fail("inventory"))
        self.assertEqual(result["status"], "PSEUDOLETTER_SOURCE_METADATA_PARTIAL")
        self.assertEqual(self.calls, [BASE])
        self.assertEqual(result["errors"], [{"error": "HTTPError", "http": 403}])
        self.assertFalse(result["protected_outcomes_read"])
