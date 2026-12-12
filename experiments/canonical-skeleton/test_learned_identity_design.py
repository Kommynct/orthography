import csv
import tempfile
import unittest
from pathlib import Path
from learned_identity_design import audit_csv,identity,FIELDS,LOOPS,LOOP_FIELDS
class DesignTest(unittest.TestCase):
    def test_complete(self):
        table=[("stimuli/1-1.png",1,11,"n"),("stimuli/1-2.png",1,12,"space")]
        header=[*FIELDS,"participant","expName",*(l+"."+k for l in LOOPS for k in LOOP_FIELDS),"key_resp_17.keys"]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test.csv"
            with p.open("w",newline="") as f:
                w=csv.DictWriter(f,header);w.writeheader()
                for l in LOOPS:
                    for r in range(2):
                        for i,t in enumerate(table):
                            d=dict(zip(FIELDS,t))
                            d.update(participant="synthetic",expName="creeples52")
                            d.update(dict(zip((l+"."+k for k in LOOP_FIELDS),(r*2+i,r,i,i,1))))
                            d["key_resp_17.keys"]="never decoded"
                            w.writerow(d)
            z=audit_csv(p,table)
            self.assertTrue(z["complete"]);self.assertEqual(z["matched_trials"],8)
    def test_identity(self):
        self.assertEqual(identity(dict(stim="stimuli/1-2.png",family="1.0",individual="12",correct="space")),("stimuli/1-2.png",1,12,"space"))
if __name__=="__main__":unittest.main()
