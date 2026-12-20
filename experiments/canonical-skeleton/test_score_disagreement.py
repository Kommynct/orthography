from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

import score_disagreement as d


class ScoreTests(unittest.TestCase):
    def test_flag_and_numeric_disagreements_are_independent(self):
        x = np.array([[.74,.3,.73,.4]])
        y = np.array([[np.nextafter(.74,1.),.31,.75,.4]])
        rec,bad = d.contrast(x,y,np.arange(1),np.arange(4))
        self.assertEqual([rec[k] for k in ("bad","over","flips","both")],[3,2,2,1])
        self.assertEqual(bad.tolist(),[[0,0],[0,1],[0,2]])
        self.assertEqual(rec["first"],[0,0])
        self.assertEqual(rec["largest"],[0,2])
        self.assertEqual(rec["flip"],[0,2])

    def test_original_pair_order_and_sparse_offset_indices(self):
        x = np.zeros((12,39210))
        y = x.copy()
        y[0,6535] = y[1,33] = 1
        rec,bad = d.contrast(x,y,np.arange(12),np.arange(39210))
        self.assertEqual(rec["first"],[1,33])
        self.assertEqual(bad.tolist(),[[1,33],[0,6535]])
        hh,rr = np.array([1,3]),np.array([0,33,120])
        _,bad = d.contrast(x,y[np.ix_(hh,rr)],hh,rr)
        self.assertEqual(bad.tolist(),[[1,33]])

    def test_invalid_and_missing_observations(self):
        for y in (np.ones((1,3)),np.array([[np.nan]]),np.array([[np.inf]])):
            with self.assertRaises(ValueError):
                d.contrast(np.ones((1,1)),y,np.arange(1),np.arange(1))
        with self.assertRaises(ValueError):
            d.by_arm(np.zeros((71,151)),151)
        block = np.arange(72*151).reshape(72,151)
        self.assertEqual(d.by_arm(block,151)[5,2*151+13],block[29,13])

    def test_real_axis_and_mask_both_directions(self):
        a = d.cloud("line0",0,"axis",0)
        b = d.cloud("line0",1,"14/raw",0)
        for reverse,source,target in ((True,a,b),(False,b,a)):
            mixed,ref,pair = d.replay(a,b,reverse,45)
            self.assertAlmostEqual(ref["at_saved"],float(pair[0]@pair[1]),places=12)
            np.testing.assert_allclose(pair[0],d.t.d.fields(source,d.t.d.GRID[[45]])[0],atol=1e-12)
            np.testing.assert_allclose(pair[1],d.t.d.fields(target,d.t.d.IDENTITY)[0],atol=1e-12)
            for result in (mixed,ref):
                self.assertGreaterEqual(result["peak"],result["at_saved"])
                self.assertEqual(result["peak"],max(result["direction_max"]))

    def test_disjoint_and_previously_clean_sets(self):
        rows = d.scope()
        self.assertEqual([k for k,r in rows.items() if r["d1_replace"]],["nine"])
        for k,r in rows.items():
            self.assertEqual(r["start_flags"],int(k!="clean"))
            self.assertEqual(r["end_flags"],0)
            self.assertEqual(r["progress"],dict(nine=k=="nine",full=k in ("nine","crossed","fresh")))

    def test_original_call_order_before_and_after_dense_check(self):
        from unittest.mock import patch
        x = np.full((12,39210),.5)
        x[:,1] = .8
        dense = x.copy()
        dense[10,-1] = .9
        old = x[:8,d.t.LAYER<=2].copy()
        old[1,0] = .8
        five = x[:,d.t.LAYER<=1].copy()
        five[1,0] = .8
        for y,expected in ((dense,"dense"),(x,"c3")):
            with TemporaryDirectory() as folder, patch.object(d,"historical",
                    side_effect=[old,x[8:,d.t.LAYER<=3]]):
                first,_,chosen = d.compare(Path(folder),x,y,x,five)
                self.assertEqual(first,expected)
                self.assertIn((1,0),chosen)
