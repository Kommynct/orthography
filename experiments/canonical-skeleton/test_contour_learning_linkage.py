import csv
import tempfile
import unittest
from pathlib import Path
from contour_learning_linkage import HEADER, FIELDS, exact_asset, diagnostic_mapping, analyze


class LinkageTest(unittest.TestCase):
    def test_structure_disambiguates_without_guessing(self):
        assets = {"HighSimilarity/a/a01.gif": 1, "LowSimilarity/a/a01.gif": 2}
        self.assertEqual(exact_asset("high_similarity", "a01.gif", assets), 1)
        self.assertEqual(exact_asset("low_similarity", "a01.gif", assets), 2)
        self.assertIsNone(exact_asset("high_similarity", "A01.gif", assets))
        self.assertIsNone(exact_asset("high_similarity", "a01", assets))
        self.assertIsNone(exact_asset("unknown", "a01.gif", assets))

    def test_diagnostic_mapping_does_not_repair(self):
        rows = [{"correct": label, "category": cat} for label,cat in
                [("Q","a"),("Q","a"),("Y","b"),("Y","b"),("P","c"),("P","c"),("P","a")]]
        mapping, count = diagnostic_mapping(rows)
        self.assertEqual(mapping, {"Q":"a","Y":"b","P":"c"})
        self.assertEqual(count, 6)
        self.assertEqual(rows[-1]["category"], "a")

    def test_tied_mapping_unresolved(self):
        rows = [{"correct": label, "category": "a"} for label in ("P","Q","Y")]
        self.assertIsNone(diagnostic_mapping(rows)[0])

    def test_response_values_do_not_affect_output(self):
        assets = {f"HighSimilarity/{c}/{c}01.gif": c for c in "abc"}
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "source.csv"
            def write(outcome):
                with p.open("w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=HEADER)
                    w.writeheader()
                    for phase in ("1", "3"):
                        for i,c in enumerate("abc"):
                            row = dict.fromkeys(HEADER, outcome)
                            row.update(subject="anonymous-reader", condition="0", trial_type=phase,
                                       trial=str(i),block="1",corr_resp=c,fileinfo=c+"01.gif",
                                       schedule="blocked",studied="1",cat_structure="high_similarity",
                                       temporal_pattern="simultaneous")
                            w.writerow(row)
            write("first")
            before = analyze(p,"high_similarity",assets)
            write("changed")
            after = analyze(p,"high_similarity",assets)
            self.assertEqual(before,after)
            self.assertEqual(before["counts"]["zero_disagreement_bijection_groups"],1)
            self.assertEqual(before["counts"]["exact_structure_filename_rows"],6)
            self.assertNotIn("anonymous-reader",str(before))
            self.assertNotIn("resp",FIELDS)
