import unittest
import numpy as np
from rtnet_evaluate import crossfit_visual, partitions, repeat_indices, paired_bootstrap, validate
from rtnet_choice import K

class TestRTNetEvaluation(unittest.TestCase):
    def test_crossed(self):
        r=np.repeat(np.arange(3),3)
        b=np.tile(np.arange(3),3)
        parts=list(partitions(r,b,3))
        self.assertEqual(len(parts),9)
        for rf,bf,tr,te in parts:
            self.assertTrue(np.all(r[tr]!=rf))
            self.assertTrue(np.all(b[tr]!=bf))
            self.assertFalse(np.any(tr&te))
            self.assertEqual(te.sum(),1)

    def test_inner_visual_excludes_outer_identity(self):
        rng=np.random.default_rng(11)
        y=np.tile(np.arange(K),5)
        f=np.repeat(np.arange(5),K)
        a=np.eye(K)[y]+rng.normal(0,.05,(len(y),K))
        z=crossfit_visual(a,y,f,0,"multiscale_kernel",5)
        # Changing held-base labels must not change any scores, including
        # inner crossfit scores and the outer predictions themselves.
        altered=y.copy(); altered[f==0]=altered[f==0][::-1]
        z2=crossfit_visual(a,altered,f,0,"multiscale_kernel",5)
        np.testing.assert_allclose(z,z2)

    def test_repeats(self):
        a,b,n=repeat_indices(np.array([1,1,2,2]),np.array([3,3,3,3]),np.array([0,1,1,0]))
        np.testing.assert_array_equal(a,[0,3]); np.testing.assert_array_equal(b,[1,2])
        self.assertEqual(n,0)
        with self.assertRaises(ValueError): repeat_indices([1,1],[3,3],[0,0])

    def test_cluster_bootstrap_zero(self):
        y=np.tile(np.arange(K),4); r=np.roll(y,1)
        p=np.full((len(y),K),1/K)
        a=paired_bootstrap(p,p,y,r,np.repeat(np.arange(4),K),np.tile(np.arange(K),4),50)
        for v in a.values():
            self.assertEqual(v["valid"],50)
            self.assertEqual(v["full_nll_delta_ci"],[0.,0.])
