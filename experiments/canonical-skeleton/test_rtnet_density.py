import unittest
import numpy as np
from rtnet_density import blocks,pooled_sd,density_scores,B,pgrad,objective,fit_bias,predict_bias,fit_prior
from rtnet_choice import design,normalize_scores

class DensityTests(unittest.TestCase):
    def test_basis(self):
        self.assertTrue(np.allclose(B.T@B,np.eye(7)))
        self.assertTrue(np.allclose(B.sum(axis=0),0))
    def test_pool(self):
        self.assertEqual(blocks(np.ones((3,84,84)),7).shape,(3,7,7))
        self.assertTrue(np.all(pooled_sd(np.zeros((3,65536),np.uint8),7)>0))
    def test_likelihood(self):
        a=np.zeros((8,28,28),np.float32)
        for k in range(8): a[k,3*k:3*k+2,5:21]=1
        q=np.repeat(np.repeat(a,3,axis=1),3,axis=2)*.2+.4
        z=density_scores(a,np.arange(8),q,np.full(8,.4),np.full(8,.8),np.full(8,.03),14)
        self.assertEqual(z.shape,(8,8))
        self.assertTrue(np.array_equal(z.argmax(axis=1),np.arange(8)))
    def test_gradient(self):
        rng=np.random.default_rng(9)
        z,_=normalize_scores(rng.normal(size=(40,8)))
        d=np.tile([0,0,1,1],10); s=np.tile([0,1,0,1],10)
        X=design(d,s,"factorial")
        params=rng.normal(0,.2,11); params[3]=-2
        p,dp=pgrad(params,z,X)
        self.assertTrue(np.allclose(p.sum(axis=1),1))
        self.assertTrue(np.allclose(dp.sum(axis=1),0))
        counts=np.array([rng.multinomial(100,v) for v in p])
        _,g=objective(params,z,X,counts)
        num=np.array([(objective(params+e*1e-5,z,X,counts)[0]-
                       objective(params-e*1e-5,z,X,counts)[0])/2e-5 for e in np.eye(11)])
        self.assertTrue(np.allclose(g,num,atol=1e-7))
        fit=fit_bias(z,d,s,counts)
        self.assertTrue(np.allclose(predict_bias(z,d,s,fit).sum(axis=1),1))
        self.assertAlmostEqual(sum(fit["response_bias"]),0)
        self.assertAlmostEqual(fit_prior(counts).sum(),1)
