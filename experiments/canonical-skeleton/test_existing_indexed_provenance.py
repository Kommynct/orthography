import unittest
from urllib.error import HTTPError
from existing_indexed_provenance import NODES, MAX_REQUESTS, Budget, inspect, related, get

def fixture():
    return {"files": [{"id": "abc12", "projects": [{"id": n, "title": "Data"}],
                       "sha256_versions": []} for n in NODES]}

def node(nid, title="Data", parent=None):
    r = {"id": nid, "attributes": {"public": True, "title": title,
          "description": "unexported description", "category": "project"}}
    if parent:
        r["relationships"] = {"parent": {"links": {"related": {"href": parent}}}}
    return r

class ExistingIndexedTests(unittest.TestCase):
    def test_requires_index(self):
        with self.assertRaises(ValueError):
            inspect({"files": []}, [], lambda _: self.fail("no request"))

    def test_ledger_skip_and_stop(self):
        calls = []
        def fetch(url):
            calls.append(url)
            raise HTTPError(url, 403, "blocked", {}, None)
        r = inspect(fixture(), [NODES[0]], fetch)
        self.assertEqual(r[0]["status"], "ledger_id_match")
        self.assertEqual(len(calls), 1)
        self.assertEqual(r[2]["status"], "not_attempted_provider_stopped")

    def test_metadata_and_generic_title(self):
        def fetch(url):
            if "/children/" in url or "/files/" in url:
                return {"data": [], "links": {"next": None}}
            return {"data": node(url.split("/")[-2])}
        r = inspect(fixture(), ["data"], fetch)
        self.assertTrue(all(x["inventory"]["complete"] for x in r))
        self.assertNotIn("unexported description", str(r))
        self.assertTrue(all(x["metadata_requests"] == 3 for x in r))

    def test_parent_exposure(self):
        def fetch(url):
            if url.endswith("/parent/"):
                return {"data": node("abcde", "Known experiment")}
            return {"data": node(url.split("/")[-2], parent=url+"parent/")}
        r = inspect(fixture(), ["abcde"], fetch)
        self.assertTrue(all(x["status"] == "possible_ledger_match_no_inventory" for x in r))

    def test_endpoint(self):
        for url in ("https://example.org/data", "https://api.osf.io/v2/files/abc12/download/",
                    "https://api.osf.io/v2/nodes/../abc12/"):
            with self.assertRaises(ValueError):
                get(url)
        with self.assertRaises(ValueError):
            related(node("abcde", parent="https://example.org/file"), "parent")

    def test_budget(self):
        b = Budget(lambda url: {})
        for i in range(MAX_REQUESTS):
            b("x")
        with self.assertRaises(OSError):
            b("x")
        self.assertEqual(b.calls, MAX_REQUESTS)

if __name__ == "__main__":
    unittest.main()
