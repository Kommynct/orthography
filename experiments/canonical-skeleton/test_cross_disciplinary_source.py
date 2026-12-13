import unittest
from urllib.parse import urlsplit, parse_qs

from cross_disciplinary_source import SOURCES, QUERIES, inspect, figshare_search

class CrossDisciplinary(unittest.TestCase):
    def test_inventory_scope(self):
        seen = []
        def fetch(url):
            parts = urlsplit(url)
            self.assertEqual(parts.netloc, "api.osf.io")
            self.assertNotIn("/download", parts.path)
            root = parts.path.split("/")[3]
            source = next(s for s in SOURCES.values() if s[0] == root)
            self.assertEqual(parse_qs(parts.query).get("view_only"),
                             parse_qs(urlsplit(source[2]).query).get("view_only"))
            seen.append(root)
            if "/children/" in parts.path:
                return {"data": []}
            return {"data": [{"attributes": {"kind": "file", "name": "private_subject_42.csv",
                                               "size": 1}, "links": {"download": "https://osf.io/abcde/download/"}}]}
        queries = []
        def search(q):
            queries.append(q)
            return []
        out = inspect(fetch, search)
        self.assertEqual(len(seen), 2 * len(SOURCES))
        self.assertEqual(queries, list(QUERIES))
        self.assertEqual(out["status"], "CROSS_DISCIPLINARY_METADATA_ONLY")
        self.assertEqual(set(out["sources"]), set(SOURCES))
        self.assertNotIn("private_subject", str(out))
        for field in ("human_outcome_values_read", "protected_outcomes_read",
                      "stimuli_downloaded", "independent_qualified"):
            self.assertFalse(out[field])
    def test_partial(self):
        def fetch(url):
            if "v79km" in url:
                raise OSError("unavailable")
            return {"data": []}
        out = inspect(fetch, lambda q: [])
        self.assertEqual(out["status"], "CROSS_DISCIPLINARY_METADATA_PARTIAL")
        self.assertFalse(out["sources"]["das_kannada"]["inventory"]["complete"])
    def test_unregistered_query(self):
        with self.assertRaises(ValueError):
            figshare_search("unregistered")
