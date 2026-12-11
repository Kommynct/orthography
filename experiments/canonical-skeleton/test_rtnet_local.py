import unittest
import numpy as np
from rtnet_local import sqdist,local_states,normalize,pgrad,objective,fit_mixture,predict_mixture
from rtnet_choice import design

class LocalTests(unittest.TestCase):
    def test_distance(self):
        a=np.array([[1.,2.],[0.,1.]])
        self.assertTrue(np.allclose(sqdist(a,a),[[0,2],[2,0]]))
    def test_states(self):
        a=np.zeros((8,28,28),np.float32)
        for k in range(8): a[k,k*3:k*3+2,6:20]=1
        z=local_states(np.repeat(a,16,axis=0),np.repeat(np.arange(8),16),a)
        self.assertEqual(z.shape,(8,5,8))
        self.assertTrue(np.array_equal(z[:,0].argmax(axis=1),np.arange(8)))
    def test_gradient_and_fit(self):
        rng=np.random.default_rng(1)
        z,_=normalize(rng.normal(size=(40,5,8)))
        d=np.tile([0,0,1,1],10); s=np.tile([0,1,0,1],10)
        X=design(d,s,"factorial"); params=np.array([.3,-.1,.2,-.6,.5,-2.])
        p,dp=pgrad(params,z,X,d)
        self.assertTrue(np.allclose(p.sum(axis=1),1))
        self.assertTrue(np.allclose(dp.sum(axis=1),0))
        counts=np.array([rng.multinomial(100,v) for v in p])
        _,grad=objective(params,z,X,d,counts)
        num=np.array([(objective(params+e*1e-5,z,X,d,counts)[0]-
                       objective(params-e*1e-5,z,X,d,counts)[0])/2e-5 for e in np.eye(6)])
        self.assertTrue(np.allclose(grad,num,atol=1e-7))
        f=fit_mixture(z,d,s,counts)
        self.assertTrue(np.allclose(predict_mixture(z,d,s,f).sum(axis=1),1))
    def test_identical_states(self):
        z=np.random.default_rng(2).normal(size=(4,1,8)).repeat(5,axis=1)
        d=np.array([0,0,1,1]); X=design(d,[0,1,0,1],"factorial")
        p,_=pgrad(np.array([0,0,0,-8,0,-3]),z,X,d)
        q,_=pgrad(np.array([0,0,0,8,0,-3]),z,X,d)
        self.assertTrue(np.allclose(p,q))
