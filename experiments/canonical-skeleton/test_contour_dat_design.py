import tempfile
import unittest
from collections import Counter
from pathlib import Path

from contour_dat_design import similarity_signals, safe_schema, scan, phase_summary


class DATDesignTest(unittest.TestCase):
    def test_metadata_no_numeric_inference(self):
        self.assertEqual(similarity_signals("HighSimilarity"),["high"])
        self.assertEqual(similarity_signals("Data_low-similarity"),["low"])
        self.assertEqual(similarity_signals("Condition 1"),[])
        self.assertEqual(similarity_signals("high similarity and low similarity"),["high","low"])
        self.assertEqual(safe_schema("Subject private-name 123"),["subject","?","#"])

    def test_complete_schedule_uses_exact_filenames_not_responses(self):
        def write(p, digits, letter):
            lines=["Subject private-reader 1","High Similarity"]
            names=[]
            for cats in ("abc","def"):
                learned=[f"{c}{i:02d}.gif" for c in cats for i in range(1,9)]
                test=[f"{c}{i:02d}.gif" for c in cats for i in range(1,17)]
                for phase,seq in (("S",learned*12),("T",test)):
                    for name in seq:
                        suffix=f"{digits} {letter}" if phase=="S" else f"{letter} {digits}"
                        lines.append(("0 "*9)+name+" "+suffix)
                        names.append(name)
            p.write_text("\n".join(lines)+"\n")
            return {"rows":len(lines),"exact_asset_token_positions":{"9":len(names)},
                    "exact_asset_tokens":[{"token":k,"rows":v} for k,v in Counter(names).items()]}
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"sample"
            prior=write(p,12,"a")
            names={f"{c}{i:02d}.gif" for c in "abcdef" for i in range(1,17)}
            meta={"folder_similarity_signals":[],"file_similarity_signals":[]}
            first=scan(p,names,prior,meta)
            write(p,99,"b")
            second=scan(p,names,prior,meta)
            self.assertEqual(first,second)
            self.assertTrue(first["complete_published_schedule_candidate"])
            self.assertTrue(first["disjoint_three_category_sets"])
            self.assertTrue(all(x["test_complete_expected_48"] for x in first["phase_diagnostics"]))
            self.assertEqual(first["consistent_literal_similarity_signal"],"high")
            self.assertFalse(first["response_semantics_certified"])
            self.assertNotIn("private-reader",str(first))

    def test_duplicate_test_filename_detected(self):
        learned=[(i,f"{c}{n:02d}.gif","S") for i,(c,n) in enumerate(
            (c,n) for c in "abc" for n in range(1,9))]
        test=[(i,f"{c}{n:02d}.gif","T") for i,(c,n) in enumerate(
            (c,n) for c in "abc" for n in range(1,17))]
        test[-1]=test[0]
        self.assertFalse(phase_summary(learned,test)["test_complete_expected_48"])
