import unittest

from contour_raw_source import classify_header, inventory
from contour_learning_design import HEADER


class ContourRawSourceTest(unittest.TestCase):
    def test_known_header(self):
        result = classify_header(",".join(HEADER).encode() + b"\n")
        self.assertTrue(result["matches_exp2_header"])
        self.assertEqual(result["header"], list(HEADER))

    def test_unrecognized_row_does_not_export_values(self):
        result = classify_header(b"reader-secret,42,a04.gif,incorrect\n")
        self.assertEqual(result["format"], "unrecognized_first_line")
        self.assertNotIn("reader-secret", str(result))
        self.assertNotIn("a04.gif", str(result))
        self.assertNotIn("incorrect", str(result))

    def test_known_fields_only(self):
        result = classify_header(b"subject\tstimulus\tresponse\tcorrect_response\n")
        self.assertEqual(result["format"], "recognized_header")
        self.assertEqual(result["header"], ["subject","stimulus","response","correct_response"])

    def test_no_private_or_unapproved_nodes(self):
        with self.assertRaises(ValueError):
            inventory("other", lambda _: self.fail("unexpected fetch"))

    def test_inventory_omits_filenames(self):
        def fetch(url):
            return {"data": [{"attributes": {"kind": "file", "name": "reader-secret.dat",
                            "size": 10, "extra": {"hashes": {"sha256": "a"*64}}},
                            "links": {"download": "https://osf.io/download/abcde/"}}],
                    "links": {}}
        rows, pages = inventory("t8wzy", fetch)
        self.assertEqual(pages, 1)
        self.assertEqual(rows[0]["actual_extension"], ".dat")
        self.assertNotIn("reader-secret", str(rows))
