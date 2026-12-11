import unittest
import inspect
import numpy as np
import structured_choice as s

class StructuredTests(unittest.TestCase):
    def setUp(self):
        self.q=np.zeros((16,4))
        self.q[5,0]=1
        self.c=np.stack([self.q,self.q.copy(),np.roll(self.q,1,axis=0),np.ones_like(self.q)])
    def test_normalization_ties_nonmatching(self):
        p=s.components(s.distances(self.q+.01,self.c,1),8)
        np.testing.assert_allclose(p.sum(axis=0),1)
        np.testing.assert_allclose(p[0],p[1])
        self.assertTrue(np.isfinite(p).all())
    def test_permutation(self):
        p=s.components(s.distances(self.q,self.c,1),4)
        order=[2,0,3,1]
        np.testing.assert_allclose(s.components(s.distances(self.q,self.c[order],1),4),p[order])
    def test_intact_parity(self):
        d=np.square(self.c-self.q).sum(axis=(1,2))
        p=np.exp(-d);p/=p.sum()
        np.testing.assert_allclose(s.components(s.distances(self.q,self.c,1),1)[:,0],p)
    def test_erasure_invariance(self):
        q=self.q.copy();q[list(s.REGIONS[0])]+=2
        np.testing.assert_allclose(s.distances(q,self.c,1)[1][0],s.distances(self.q,self.c,1)[1][0],atol=1e-12)
    def test_binding_invariance(self):
        i,j=s.EDGES[4]
        q=self.q.copy();q[[i,j]]=q[[j,i]]
        a,_,b=s.distances(q,self.c,1)
        x,_,y=s.distances(self.q,self.c,1)
        np.testing.assert_allclose(np.logaddexp(-a,-b[4]),np.logaddexp(-x,-y[4]))
    def test_no_identity_oracle(self):
        self.assertEqual(tuple(inspect.signature(s.distances).parameters),("query","candidates","scale"))
    def test_geometry_permutation(self):
        f=np.stack([self.q,self.c[2],self.c[3]])
        q=np.array([0,1,2]);o=np.tile(q,(3,1))
        a=s.candidate_components(f,q,o,s.feature_scale(f))
        perm=np.array([2,0,1])
        b=s.candidate_components(f[perm],q,o,s.feature_scale(f))
        np.testing.assert_allclose(b,a[:,perm][:,:,perm],atol=1e-12)
    def test_fit(self):
        f=np.stack([self.q,self.c[2],self.c[3]])
        q=np.array([0,1,2]);o=np.tile(q,(3,1))
        g=s.candidate_components(f,q,o,s.feature_scale(f))
        counts=np.array([[9,1,0],[1,9,0],[0,0,10]])
        fit=s.fit(g,counts,np.ones(3,dtype=bool),s.STATES["complete"])
        p=s.apply(g,fit,np.arange(3))
        np.testing.assert_allclose(p.sum(axis=1),1)
        self.assertEqual(len(fit["profile"]),len(s.BETAS))
    def test_invalid(self):
        for scale in (0,-1,float("nan")):
            with self.assertRaises(ValueError):s.distances(self.q,self.c,scale)
        with self.assertRaises(ValueError):s.feature(np.zeros((128,128)))
    def test_risk_not_globally_capped(self):
        p=s.components(s.distances(self.q,self.c,1),512)
        self.assertGreater(p[1,0],.49)
    def test_grid_direct_parity(self):
        f=np.stack([self.q,self.c[2],self.c[3]])
        q=np.array([2,0]);o=np.array([[0,2],[1,0]])
        g=s.candidate_components(f,q,o,s.feature_scale(f))
        for i in range(2):
            np.testing.assert_allclose(g[3,i],s.components(s.distances(f[q[i]],f[o[i]],s.feature_scale(f)),s.BETAS[3]))

if __name__=="__main__":
    unittest.main()
