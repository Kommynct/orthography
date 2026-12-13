import unittest
from familiar_family_schema import manifest, text_schema, wiens_diagnostic, WIENS_DOI, WIENS_ID


class FamiliarSchemaTests(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(len(manifest()), 6)

    def test_eprime_field_names_only(self):
        raw = ("*** Header Start ***\nSubject: SECRET\n*** Header End ***\n"
               "*** LogFrame Start ***\nTrial: 1\nTarget: X\nResponse: SECRET\n"
               "*** LogFrame End ***\n").encode("utf-16")
        report = text_schema(raw)
        self.assertEqual(report["frame_markers"], 4)
        self.assertIn("response", report["masked_field_names"])
        self.assertNotIn("SECRET", str(report))
        self.assertEqual(report["participant_data_rows_interpreted"], 0)

    def test_tabular(self):
        report = text_schema(b"Subject\tTrial\tTarget\tResponse\nSECRET\t1\tA\tB\n")
        self.assertEqual(report["table"]["columns"], 4)
        self.assertIn("response", report["table"]["masked_header"])
        self.assertNotIn("SECRET", str(report))

    def test_wiens_mismatch_never_inventory(self):
        head = lambda: {"redirect": None, "body_read": False}
        fetch = lambda _: {"data": []}
        bad = wiens_diagnostic(lambda _: {"id": WIENS_ID, "doi": "wrong", "files": [{"name": "SECRET"}]}, head, fetch)
        self.assertFalse(bad["exact_doi_match"])
        self.assertEqual(bad["files"], [])
        good = wiens_diagnostic(lambda _: {"id": WIENS_ID, "doi": WIENS_DOI,
            "files": [{"id": 1, "name": "EEG_SECRET.zip", "size": 10}]}, head, fetch)
        self.assertTrue(good["exact_doi_match"])
        self.assertIn("eeg", good["files"][0]["role_hints"])
        self.assertFalse(good["eeg_downloaded"])
        self.assertNotIn("SECRET", str(good))


if __name__ == "__main__":
    unittest.main()
