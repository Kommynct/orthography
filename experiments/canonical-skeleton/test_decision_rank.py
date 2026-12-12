import unittest
import numpy as np
from decision_rank import top,rank,noise_bank,grid_fit,controls,mixture_fit,metrics,VALID,MASK,SIGMA
class Rank(unittest.TestCase):
    def test_symmetric(self):
        np.testing.assert_allclose(top(np.zeros(6)),np.ones(6)/6,atol=1e-10)
        np.testing.assert_allclose(rank(np.zeros(6)),MASK/5,atol=1e-10)
        a=np.array([0.,.5,-.2,1.2,.7,-.8])
        np.testing.assert_allclose(rank(a),rank(a+3),atol=1e-10)
        np.testing.assert_allclose(rank(a).sum(axis=1),1,atol=1e-10)
    def test_noise(self):
        mu=np.tile(np.arange(6)*.2,(6,1))
        a=noise_bank(mu,2,12)
        np.testing.assert_allclose(a.sum(axis=3),1)
        self.assertTrue(np.all(a[:,:,np.arange(6),np.arange(6)]==0))
        c=np.rint(a[3]*100000).astype(int);c[~VALID]=0
        self.assertEqual(grid_fit(a,c)[0],3)
    def test_mixture(self):
        mu=np.eye(6)*1.5
        first=np.stack([top(v) for v in mu])
        r=np.stack([rank(v) for v in mu])
        c=controls(mu,first,np.zeros((6,6,6)))
        a=[r,c["summary_random"],c["summary_strategic"]]
        p=.2*a[0]+.3*a[1]+.5*a[2]
        n=np.rint(p*1000000).astype(int);n[~VALID]=0
        v,f=mixture_fit(a,n)
        np.testing.assert_allclose(v,p,atol=.002)
        m=metrics(v[None],n[None])
        self.assertLess(m["max_directed_error"],.001)
