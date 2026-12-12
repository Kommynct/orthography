import unittest
import numpy as np
from decision_pair import predict,metrics
from decision_rank import top
from wse_admission import raw_blocks,classify,admit
class PairAndAdmission(unittest.TestCase):
    def test_symmetric(self):
        a=np.zeros((6,6));first=np.stack([top(r) for r in a])
        p,z=predict(a,first,np.zeros((6,6,2))+1)
        for name,x in p.items():
            expected=np.full((6,6),11/18 if name=="summary_strategic_diagnostic" else .5)
            np.fill_diagonal(expected,.5)
            np.testing.assert_allclose(x,expected,atol=1e-10)
    def test_summary(self):
        a=np.eye(6)*1.5;first=np.stack([top(r) for r in a])
        p,z=predict(a,first,np.ones((6,6,2)))
        self.assertTrue(p["population"][0,1]>p["summary_random"][0,1])
        c=np.ones((1,6,6,2));c[:,np.arange(6),np.arange(6)]=0
        self.assertAlmostEqual(metrics(np.full((1,6,6),.5),c)["binary_nll"],np.log(2))
    def test_design_admission(self):
        t=["AXIES"]*96
        b=raw_blocks(b"This session is for Word trials only\nRAW DATA for Word trials\n Separation Version Side Word Correct Word# Response\n .20 Word 1 Left AXIS 0 0 Q\n")
        # Official formatting has leading zero; source-only parser excludes malformed raw rows.
        self.assertEqual(len(b[0]["rows"]),0)
        b=raw_blocks(b"This session is for Word trials only\nRAW DATA for Word trials\n Separation Version Side Word Correct Word# Response\n 0.20 Word 1 Left AXIS 0 0 Q\n")
        n=raw_blocks(b"This session is for NonWord trials only\nRAW DATA for NonWord trials\n Separation Version Side Word Correct Word# Response\n 0.20 Word 1 Left SAIX 0 0 Q\n")
        self.assertEqual(classify(b[0],t)[0],[])
        self.assertEqual(classify(n[0],t)[0],[])
        eligible,r=admit({"private":[b[0],n[0],b[0]]},t)
        self.assertEqual(len(eligible),1)
        self.assertEqual(r["duplicate_exact_row_byte_blocks"],{"word":1})
        self.assertNotIn("private",str(r))

    def test_terminal_summary_grammar(self):
        raw=b"RAW DATA for Word trials\n Separation Version Side Word Correct Word# Response\n 0.20 Word 1 Left AXIS 0 0 Q\n Separation Version Side Trials Correct\n 0.20 Word 1 Left 6 83.3\n 0.27 Word 2 Right 0 no data\n"
        b=raw_blocks(raw)[0]
        self.assertEqual(b["footer_rows"],2)
        self.assertEqual(b["bad_prefix"],0)
        self.assertEqual(len(b["rows"]),1)
        self.assertEqual(classify(b,["AXIES"]*96)[0],[])
    def test_unmarked_or_interleaved_summary_rejected(self):
        base=b"RAW DATA for Word trials\n Separation Version Side Word Correct Word# Response\n 0.20 Word 1 Left AXIS 0 0 Q\n"
        for suffix in (b" 0.20 Word 1 Left 6 83.3\n",b" Separation Version Side Trials Correct\n 0.20 Word 1 Left 6 83.3\n 0.20 Word 1 Left AXIS 0 1 Q\n",b" 0.20 Word 1 Left AXIS 0 0 Q extra\n"):
            b=raw_blocks(base+suffix)[0]
            self.assertEqual(b["bad_prefix"],1)
            self.assertEqual(b["footer_rows"],0)
            self.assertIn("raw_header_or_unparsed_row",classify(b,["AXIES"]*96)[0])
    def test_duplicate_metadata_cannot_hide_bad_block(self):
        raw=b"RAW DATA for Word trials\n Separation Version Side Word Correct Word# Response\n 0.20 Word 1 Left AXIS 0 0 Q\n"
        b=raw_blocks(raw)[0]
        bad=raw_blocks(raw+b" 0.20 Word 1 Left malformed\n")[0]
        n=raw_blocks(b"RAW DATA for NonWord trials\n Separation Version Side Word Correct Word# Response\n 0.20 Word 1 Left SAIX 0 0 Q\n")[0]
        eligible,r=admit({"private":[b,bad,n]},["AXIES"]*96)
        self.assertEqual(len(eligible),0)
        self.assertEqual(r["group_exclusion_reasons"]["raw_header_or_unparsed_row"],1)
