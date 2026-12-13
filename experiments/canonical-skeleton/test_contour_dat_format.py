import tempfile
import unittest
from pathlib import Path

from contour_dat_format import token_kind, scan


class ContourDATFormatTest(unittest.TestCase):
    paths = {"HighSimilarity/a/a01.gif", "LowSimilarity/a/a01.gif"}
    names = {"a01.gif"}
    stems = {"a01"}

    def test_exact_and_candidate_separated(self):
        args = (self.paths, self.names, self.stems)
        self.assertEqual(token_kind("a01.gif", *args), "exact_asset_basename")
        self.assertEqual(token_kind("HighSimilarity/a/a01.gif", *args), "exact_asset_relative_path")
        self.assertEqual(token_kind("a01", *args), "asset_stem_candidate_only")
        self.assertEqual(token_kind("A01.GIF", *args), "nonexact_asset_like")
        self.assertNotEqual(token_kind("a1.gif", *args), "exact_asset_basename")

    def test_only_source_syntax_not_values(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "data.dat"
            def write(code, number):
                p.write_text(f"participant-secret 1 a01.gif {code} {number}\n")
            write("a", 100)
            x = scan(p, self.paths, self.names, self.stems)
            write("b", 999)
            y = scan(p, self.paths, self.names, self.stems)
            self.assertEqual(x, y)
            self.assertEqual(x["rows"], 1)
            self.assertEqual(x["exact_asset_token_positions"], {2: 1})
            self.assertNotIn("participant-secret", str(x))
            self.assertFalse(x["response_semantics_certified"])
            self.assertFalse(x["exact_trial_image_linkage_certified"])

    def test_complete_length_is_not_reader_eligibility(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "data.dat"
            p.write_text("1 a01 3 4\n" * 672)
            x = scan(p, self.paths, self.names, self.stems)
            self.assertTrue(x["matches_published_complete_row_count"])
            self.assertFalse(x["exact_trial_image_linkage_certified"])
            self.assertEqual(x["exact_asset_tokens"], [])
