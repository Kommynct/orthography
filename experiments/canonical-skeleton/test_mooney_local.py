import unittest
import numpy as np
from mooney_local import centered_unit,correspondence,select_assets,TREE,SIDE,optical,summarize

class Local(unittest.TestCase):
    def test_identity_and_shift(self):
        a=np.eye(9,dtype=np.float32)
        reg,f,r,fi,ri=correspondence(a,a,3)
        np.testing.assert_array_equal(reg,np.ones(9))
        np.testing.assert_array_equal(fi,np.arange(9))
        b=a.copy();b[[0,1]]=b[[1,0]]
        reg,f,r,fi,ri=correspondence(a,b,3)
        self.assertEqual(reg[0],0)
        self.assertEqual(f[0],1)
        self.assertEqual(fi[0],1)
        self.assertEqual(ri[1],0)
    def test_reject_far_match(self):
        a=np.eye(9,dtype=np.float32)
        b=a.copy();b[[0,8]]=b[[8,0]]
        _,f,_,fi,_=correspondence(a,b,3)
        self.assertEqual(f[0],0)
        self.assertNotEqual(fi[0],8)
    def test_zero_optical(self):
        a=np.ones((2,224,224,3),np.uint8)
        v=optical(a)
        self.assertTrue(v["zero_global"].all())
        self.assertEqual(v["registered_mean"][0],0)
        self.assertEqual(v["local_symmetric_mean"][0],0)
        with self.assertRaises(ValueError):centered_unit(np.ones((1,4)))
    def test_deterministic_selection(self):
        entries=[{"type":"blob","path":f"stim/{kind}/c{i}_{kind}.jpg","sha":"a"*40,"size":10}
                 for i in range(1854) for kind in ("gray","mooney")]
        x=select_assets({"sha":TREE,"truncated":False,"tree":entries},16)
        y=select_assets({"sha":TREE,"truncated":False,"tree":entries[::-1]},16)
        self.assertEqual(x,y)
        self.assertEqual(len(x),32)
        self.assertEqual(len({v["concept"] for v in x}),16)
        self.assertTrue(all(x[i]["concept"]==x[i+1]["concept"] for i in range(0,len(x),2)))
    def test_summary_bounds(self):
        a=np.eye(SIDE*SIDE,dtype=np.float32)[None,:,:]
        v=summarize(np.ones(1),a,a)
        np.testing.assert_allclose(v["registered_mean"],1)
        np.testing.assert_allclose(v["local_symmetric_mean"],1)
