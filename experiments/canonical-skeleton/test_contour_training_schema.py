import hashlib
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from contour_training_schema import physical_records, reconcile, decimal, close_printed, options, aggregate_key_diagnostics, aggregate, aggregate_subject

class TrainingSchema(unittest.TestCase):
    def test_test_branch_never_decodes_selected_hit_or_rt(self):
        lines=["Data for subject 271 in condition 8",
               "First images in groups 1, 2 and 3. Second are 4, 5 and 6",
               "271 8 1 1 1 2 3 0 400 a01.gif 1 q",
               "271 8 3 1 5 PRIVATE 3 PRIVATE PRIVATE a02.gif q 1"]
        loc=[[2,"a01.gif"],[3,"a02.gif"]]
        old={"complete_schedule":True,
             "source_row_filename_sha256":hashlib.sha256(json.dumps(loc,separators=(",",":")).encode()).hexdigest()}
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"test.dat";path.write_text("\n".join(lines)+"\n")
            subject,groups,records,count=physical_records(path,{"a01.gif","a02.gif"},old)
        self.assertEqual(subject,(271,8))
        self.assertEqual(groups,[(1,2,3,4,5,6)])
        self.assertEqual(count,2)
        self.assertEqual(records[0][8:],(2,0,400))
        self.assertEqual(records[1][8:],(None,None,None))

    def test_unique_independent_aggregate_mapping(self):
        rows=[];readers=[]
        for i,structure in enumerate(("high","low")):
            halves=[]
            for h,schedule in enumerate(("blocked","interleaved")):
                blocks=[]
                for b in range(4):
                    hits=30+i*12+h*5+b
                    blocks.append({"index":b,"raw":b+1,"hits":hits,"rt_all":72*500,"rt_correct":hits*500})
                    rows.append((1,b+1,str(h+1),str(i+1),
                                 (Decimal(hits)/72).quantize(Decimal("0.000000000000001")),Decimal(500)))
                halves.append({"half":h,"schedule":schedule,"blocks":blocks})
            readers.append({"file_index":i,"subject":1,"structure":structure,"halves":halves,"eligible":True})
        result,eligible=reconcile(rows,readers)
        self.assertEqual(eligible,{0,1})
        self.assertEqual(result["unique_accuracy_mappings"],1)
        self.assertEqual(result["best_accuracy_matching_rows"],16)
        self.assertTrue(result["exact_eligibility_membership"])
        bad=list(rows);bad[0]=(*bad[0][:4],Decimal(0),bad[0][5])
        result,eligible=reconcile(bad,readers)
        self.assertIsNone(eligible)
        self.assertEqual(result["unique_accuracy_mappings"],0)

    def test_exact_printed_precision(self):
        self.assertTrue(close_printed(decimal("0.416666666666667"),Decimal(30)/72,1))
        self.assertFalse(close_printed(Decimal("0.4"),Decimal(30)/72,1))
        self.assertEqual(options(["unexpected","other"],("high","low"),{}),[])

    def test_masked_key_diagnostics_do_not_read_outcomes(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"summary.csv"
            path.write_text("subject,block,schedule,cat_structure,mean_acc,mean_rt\n"
                            "high_271,Block1,blocked,high,PRIVATE,PRIVATE\n"
                            "low_271,Block2,interleaved,low,PRIVATE,PRIVATE\n")
            result=aggregate_key_diagnostics(path)
        self.assertEqual(result["rows"],2)
        self.assertEqual(result["noninteger_key_rows"],{"subject":2,"block":2})
        self.assertEqual(result["key_formats"]["subject"],{"high_#":1,"low_#":1})
        self.assertEqual(result["key_formats"]["block"],{"block#":2})
        self.assertNotIn("271",json.dumps(result))
        self.assertNotIn("PRIVATE",json.dumps(result))

    def test_structural_suffix_preserves_structure_specific_subjects(self):
        self.assertEqual(aggregate_subject("271_Foo"),(271,"Foo"))
        with self.assertRaises(ValueError):
            aggregate_subject("271")
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"summary.csv"
            header="subject,block,schedule,cat_structure,mean_acc,mean_rt\n"
            high="1_Foo,1,blocked,high_sim,0.5,500\n"
            low="1_Bar,1,blocked,low_sim,0.5,500\n"
            path.write_text(header+high+low)
            rows=aggregate(path)
            self.assertEqual([r[:4] for r in rows],
                             [(1,1,"blocked","high_sim"),(1,1,"blocked","low_sim")])
            path.write_text(header+high+low.replace("_Bar","_Foo"))
            with self.assertRaisesRegex(ValueError,"suffix partition"):
                aggregate(path)
            path.write_text(header+high+low+high.replace("1_Foo","01_Foo"))
            with self.assertRaisesRegex(ValueError,"suffix partition"):
                aggregate(path)
