import csv
import tempfile
import unittest
from pathlib import Path

from contour_learning_design import HEADER, FIELDS, match_asset, summarize


class ContourDesignTest(unittest.TestCase):
    def test_exact_basename_not_inferred(self):
        assets = {"a.gif": [0], "b.gif": [1, 2]}
        self.assertEqual(match_asset("folder/a.gif", assets), 0)
        self.assertEqual(match_asset("folder\\a.gif", assets), 0)
        self.assertIsNone(match_asset("a", assets))
        self.assertIsNone(match_asset("A.gif", assets))
        self.assertIsNone(match_asset("b.gif", assets))

    def test_response_invariance(self):
        assets = [{"path": "x/a.gif"}, {"path": "y/b.gif"}]
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "source.csv"
            def write(response):
                with p.open("w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=HEADER)
                    w.writeheader()
                    for trial, file, target in ((1, "a.gif", "c1"), (2, "b.gif", "c2")):
                        row = {k: "unused" for k in HEADER}
                        row.update(subject="reader-secret", condition="one", trial_type="study",
                                   trial=trial, block=1, corr_resp=target, fileinfo=file,
                                   schedule="blocked", studied="1", cat_structure="high",
                                   temporal_pattern="sequential", resp=response, hit=response,
                                   RT=response, rt_correct=response)
                        w.writerow(row)
            write("first")
            a = summarize(p, assets)
            write("different")
            b = summarize(p, assets)
            self.assertEqual(a, b)
            self.assertEqual(a["counts"]["exact_unique_basename_rows"], 2)
            self.assertNotIn("reader-secret", str(a))
            self.assertNotIn("resp", FIELDS)
            self.assertFalse(a["offer_set_certified"])
