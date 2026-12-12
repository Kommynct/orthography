import csv
import tempfile
import unittest
from pathlib import Path
from loaiza_design_audit import design_audit, design_rows, excerpts

class DesignAuditTests(unittest.TestCase):
    def test_design_projection_and_pair_denominator(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"a.csv"
            header=["ID","block","trial","setSize","test_1targ","test_2lure","test_3new","study_shapes1","study_shapes2","response","recall_targ","duration","age"]
            with p.open("w",newline="") as f:
                w=csv.writer(f);w.writerow(header)
                w.writerow(["private-reader","test",1,2,"shape1","shape2","shape3","shape1","shape2","PRIVATE_OUTCOME","INVALID","PRIVATE_RT","PRIVATE_AGE"])
            rows=list(design_rows(p))
            self.assertNotIn("response",rows[0])
            stats,_,_=design_audit(p)
            self.assertEqual(stats["test_rows"],1)
            self.assertEqual(stats["directed_offer_pairs"],2)
            self.assertEqual(stats["study_literal_checks"],{})
            self.assertNotIn("private-reader",str(stats))
            self.assertNotIn("PRIVATE_OUTCOME",str(stats))
    def test_source_snippets(self):
        s=excerpts("a = 1;\nthis.data.test_1targ = options[0];\nvar x='data:image/png;base64,foo test_1targ';")
        self.assertEqual(len(s),1)
        self.assertIn("test_1targ",s[0]["source"])

if __name__=="__main__":unittest.main()
