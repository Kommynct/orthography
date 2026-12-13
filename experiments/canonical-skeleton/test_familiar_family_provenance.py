import unittest
from familiar_family_provenance import osf_inventory, wiens, wiens_record, predecessor, WIENS_DOI, WIENS_ID


class FamiliarFamilyTests(unittest.TestCase):
    def test_osf_metadata_only(self):
        def get(url):
            if url.endswith("/nodes/gqstj/"):
                return {"data": {"id": "gqstj", "attributes": {"public": True, "title": "paper"}}}
            self.assertIn("/nodes/gqstj/", url)
            self.assertNotIn("download", url)
            return {"data": []}
        result = osf_inventory("scaltritti", get)
        self.assertTrue(result["inventory"]["complete"])
        self.assertEqual(result["inventory"]["file_count"], 0)

    def record(self, url):
        return {"data": [{"id": WIENS_DOI, "attributes": {
            "url": url, "titles": [{"title": "Exact registration"}]}}]}

    def test_wiens_requires_exact_registration(self):
        with self.assertRaises(ValueError):
            wiens_record(lambda _: self.record("https://example.com/articles/data/26879077"))
        with self.assertRaises(ValueError):
            wiens_record(lambda _: self.record("https://figshare.com/articles/data/999"))
        expected = "https://example.figshare.com/articles/dataset/task/26879077"
        out = wiens(lambda _: self.record(expected),
                    lambda _: {"id": WIENS_ID, "doi": WIENS_DOI, "version": 1,
                               "license": {"name": "CC BY 4.0"},
                               "files": [{"id": 123, "name": "EEG_subject123.zip", "size": 100}]})
        self.assertEqual(out["registration"]["landing_url"], expected)
        self.assertFalse(out["eeg_downloaded"])
        self.assertIn("eeg", out["files"][0]["role_hints"])
        self.assertNotIn("subject123", str(out))

    def test_predecessor_rejects_pdf(self):
        out = predecessor(lambda: (302, "https://www.jstage.jst.go.jp/article/test/_pdf"),
                          lambda _: self.fail("PDF followed"))
        self.assertIsNone(out["landing"])

    def test_predecessor_legacy_http(self):
        path = "/article/test/1/2/3/_article/-char/ja"
        out = predecessor(lambda: (301, "http://www.jstage.jst.go.jp" + path),
                          lambda url: {"url": url})
        self.assertEqual(out["landing"]["url"], "https://www.jstage.jst.go.jp" + path)


if __name__ == "__main__":
    unittest.main()
