import tempfile
import unittest
from pathlib import Path
import numpy as np
from mooney_precheck import parity,selected_design,static_semantics,CSV_IDS

class Precheck(unittest.TestCase):
    def test_parity(self):
        self.assertIn(parity(b"reader","a"),(0,1))
        self.assertEqual(parity(b"reader","a"),parity(b"reader","a"))
    def test_static_semantics(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"script.py"
            p.write_text("raise RuntimeError('not executed')\nif recog[0] == 0 and recog[1] == 1:\n    pass\n")
            self.assertTrue(any("recog[0] == 0" in x["expression"] for x in static_semantics(p)))
    def test_crossed_groups_and_incomplete(self):
        cs=[f"c{i}" for i in range(24)]
        assets={(k,c):"a" for k in ("gray","mooney") for c in cs}
        with tempfile.TemporaryDirectory() as t:
            paths=[];files=[]
            for fi,ident in enumerate(CSV_IDS):
                p=Path(t)/ident
                paths.append(p)
                rows=["subject,designmatrix_ID,trial_number,run,condition,filename,image,subj_recog,verbal_id"]
                for r in range(16):
                    for c in cs:
                        for k,condition in enumerate(("pre-disambiguation","gray","post-disambiguation")):
                            if r==0 and c=="c0" and k==2:continue
                            kind="gray" if k==1 else "mooney"
                            rows.append(f"s{r},d{fi},{k+1},1,{condition},stim/{c}_{kind}.jpg,{c},secret,private")
                p.write_text("\n".join(rows)+"\n")
                files.append({"file_id":ident,"counts":{"recorded_rows":len(rows)-1}})
            arrays,stats=selected_design(paths,cs,assets,{"mooney":{"files":files}})
            self.assertEqual(stats["complete_triplets"],8*(16*24-1))
            self.assertEqual(stats["incomplete_recorded_rows"],16)
            self.assertEqual(stats["reader_tokens_in_multiple_files"],16)
            self.assertEqual(sum(x["test"] for x in stats["folds"]),stats["complete_triplets"])
            self.assertEqual(arrays["records"].shape[1],7)
            self.assertFalse(any(v.dtype.kind in "OUS" for v in arrays.values()))
