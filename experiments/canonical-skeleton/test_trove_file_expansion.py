import unittest
from urllib.error import HTTPError
from test_trove_file_discovery import fixture
from trove_file_expansion import query_url, search, inspect_nodes, NODES, QUERIES

class TroveExpansionTests(unittest.TestCase):
    def test_query_bounds(self):
        self.assertIn("page%5Bsize%5D=100", query_url("a + b", 100))
        with self.assertRaises(ValueError):
            query_url("a", 101)

    def test_dedup_prior(self):
        prior = {"files": [{"id": "abc12", "projects": [{"id": "def34"}]}]}
        r = search([], prior, lambda url: fixture())
        self.assertEqual(r["unique_files"], 1)
        self.assertEqual(r["new_files"], 0)
        self.assertEqual(r["new_project_ids"], 0)
        self.assertTrue(all(q["complete"] for q in r["queries"]))
        self.assertEqual(len(r["files"][0]["queries"]), len(QUERIES))

    def test_provider_stop(self):
        calls = []
        def fetch(url):
            calls.append(url)
            raise HTTPError(url, 403, "blocked", {}, None)
        r = search([], {"files": []}, fetch)
        self.assertEqual(len(calls), 1)
        self.assertEqual(r["queries"][1]["status"], "not_attempted")

    def test_node_ledger_skip(self):
        calls = []
        def fetch(url):
            calls.append(url)
            raise HTTPError(url, 429, "rate limited", {}, None)
        r = inspect_nodes([NODES[0]], fetch)
        self.assertEqual(r[0]["status"], "ledger_match_no_request")
        self.assertEqual(len(calls), 1)
        self.assertEqual(r[2]["status"], "not_attempted")

    def test_public_inventory_projection(self):
        def fetch(url):
            if "/children/" in url or "/files/" in url:
                return {"data": [], "links": {"next": None}}
            node = url.split("/")[-2]
            return {"data": {"id": node, "attributes": {
                "public": True, "title": "Example",
                "description": "unexported description", "category": "project"}}}
        r = inspect_nodes([], fetch)
        self.assertEqual(len(r), len(NODES))
        self.assertTrue(all(x["recursive_inventory_complete"] for x in r))
        self.assertNotIn("unexported description", str(r))

if __name__ == "__main__":
    unittest.main()
