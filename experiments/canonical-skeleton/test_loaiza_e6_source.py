import csv
import tempfile
import unittest
from pathlib import Path
from loaiza_e6_source import design_check, code_windows

class E6SourceTests(unittest.TestCase):
    def test_source_design_projection(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"data.csv"
            h=["ID","block","trial","setSize","ltmCond","retroCueCond","test_1targ","test_2lure","test_3new","study_shapes1","study_shapes2","study_shapes3","retroCueItem1","retroCueItem2","lure_cued1","response"]
            with p.open("w",newline="") as f:
                w=csv.writer(f);w.writerow(h);w.writerow(["reader","test",1,2,"abstract","no-cue",0,1,2,0,1,2,-1,-1,-1,"SECRET"])
            # Only one family in this synthetic fixture; add one concrete trial.
            with p.open("a",newline="") as f:
                csv.writer(f).writerow(["reader","test",2,2,"concrete","no-cue",0,1,2,0,1,2,-1,-1,-1,"SECRET"])
            imgs=[{"condition":c,"number":i} for c in ("abst","conc") for i in range(3)]
            x=design_check(p,imgs)
            self.assertEqual(x["checks"]["target_in_first_n"],2)
            self.assertEqual(x["checks"]["new_not_in_first_n"],2)
            self.assertEqual(x["checks"]["new_in_tail"],2)
            self.assertEqual(x["checks"]["offers_all_in_png_id_plus_0"],2)
            self.assertEqual(x["family_specific_directed_pairs"],4)
            self.assertNotIn("SECRET",str(x))
            self.assertEqual(x["cue_mapping_joint"],[{"cue":"no-cue","a_missing":True,"b_missing":True,"a_valid":False,"b_valid":False,"a_target":False,"b_target":False,"a_lure":False,"b_lure":False,"previous_lure_label":-1,"count":2}])
    def test_code_windows(self):
        out=code_windows("a=1;\nthis.data.test_1targ = 2;\nvar asset='data:image/png;base64,AB';")
        self.assertIn("test_1targ",out)
        self.assertNotIn("base64",str(out))
if __name__=="__main__":unittest.main()
