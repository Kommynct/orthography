import unittest
from urllib.error import HTTPError
from trove_file_discovery import FILE_TYPE, QUERIES, discover, parse_page, query_url

def fixture():
    return {
        "data": {"type": "index-card-search", "attributes": {"totalResultCount": 1},
                 "relationships": {"searchResultPage": {"data": [{"id": "result"}]}}},
        "included": [
            {"type": "search-result", "id": "result",
             "relationships": {"indexCard": {"data": {"id": "card"}}}},
            {"type": "index-card", "id": "card", "attributes": {"resourceMetadata": {
                "@id": "https://osf.io/abc12", "resourceType": [{"@id": "File"}],
                "fileName": [{"@value": "private_subject_name.csv"}],
                "filePath": [{"@value": "/raw/secret/private_subject_name.csv"}],
                "isContainedBy": [{"@id": "https://osf.io/def34",
                                   "title": [{"@value": "Example research"}],
                                   "creator": [{"foaf:familyName": [{"@value": "Example"}]}]}],
                "osf:hasFileVersion": [{"dcterms:requires": [
                    {"@id": "urn:checksum:sha-256::" + "a" * 64}]}],
            }}}
        ]
    }

class TroveTests(unittest.TestCase):
    def test_endpoint(self):
        url = query_url("fileName", "codebook")
        self.assertTrue(url.startswith("https://share.osf.io/trove/index-card-search?"))
        self.assertIn("cardSearchFilter%5BresourceType%5D", url)
        self.assertIn("https%3A%2F%2Fosf.io%2Fvocab%2F2022%2FFile", url)
        with self.assertRaises(ValueError):
            query_url("bad", "x")

    def test_page_projection(self):
        total, records = parse_page(fixture(), ["old def34 example"])
        self.assertEqual(total, 1)
        r = records[0]
        self.assertEqual(r["id"], "abc12")
        self.assertEqual(r["sha256_versions"], ["a" * 64])
        self.assertEqual(r["projects"][0]["ledger_string_matches"], ["Example", "def34"])
        self.assertNotIn("private_subject_name", str(r))
        self.assertNotIn("secret", str(r))

    def test_dedup(self):
        result = discover([], lambda url: fixture())
        self.assertEqual(result["unique_files"], 1)
        self.assertEqual(result["unique_project_ids"], 1)
        self.assertEqual(len(result["files"][0]["queries"]), len(QUERIES))

    def test_empty(self):
        result = discover([], lambda url: {
            "data": {"type": "index-card-search", "attributes": {"totalResultCount": 0}}})
        self.assertFalse(result["control_positive"])
        self.assertTrue(all(r["complete"] for r in result["queries"]))

    def test_stop(self):
        calls = []
        def fetch(url):
            calls.append(url)
            raise HTTPError(url, 429, "rate limited", {}, None)
        result = discover([], fetch)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["queries"][1]["status"], "not_attempted")

    def test_nonfile(self):
        doc = fixture()
        doc["included"][1]["attributes"]["resourceMetadata"]["resourceType"] = [{"@id": "Project"}]
        with self.assertRaises(ValueError):
            parse_page(doc, [])

if __name__ == "__main__":
    unittest.main()
