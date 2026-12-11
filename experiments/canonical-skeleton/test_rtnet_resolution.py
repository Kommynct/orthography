import unittest
import numpy as np
from rtnet_resolution import MODES,config,distribution,objective,fit,predict,prepare
from rtnet_choice import design

class ResolutionTests(unittest.TestCase):
    def setUp(self):
        self.rng=np.random.default_rng(186)
        self.z,_=prepare(self.rng.normal(size=(24,2,8)))
        self.d=np.tile([0,0,1,1],6)
        self.s=np.tile([0,1,0,1],6)
        self.X=design(self.d,self.s,"factorial")
    def params(self,mode):
        mix,dep=config(mode)
        a=self.rng.normal(0,.3,11+2*mix+(dep!="independent"))
        a[3]=-2
        return a
    def test_all_modes(self):
        for mode in MODES:
            params=self.params(mode)
            p,J,dJ=distribution(params,self.z,self.X,self.d,mode)
            self.assertTrue(np.allclose(J.sum(axis=1),p))
            self.assertTrue(np.allclose(J.sum(axis=2),p))
            self.assertTrue(np.allclose(J,J.transpose(0,2,1)))
            self.assertTrue(np.allclose(dJ.sum(axis=(1,2)),0))
            c=np.stack([self.rng.multinomial(30,v.ravel()).reshape(8,8) for v in J])
            _,grad=objective(params,self.z,self.X,self.d,c,mode)
            num=np.array([(objective(params+e*1e-5,self.z,self.X,self.d,c,mode)[0]-
                           objective(params-e*1e-5,self.z,self.X,self.d,c,mode)[0])/2e-5 for e in np.eye(len(params))])
            self.assertTrue(np.allclose(grad,num,atol=1e-7))
    def test_identical_state(self):
        p=self.params("resolution_shared")
        z=self.z[:,:1].repeat(2,axis=1)
        _,a,_=distribution(p,z,self.X,self.d,"resolution_shared")
        p[-1]+=3
        _,b,_=distribution(p,z,self.X,self.d,"resolution_shared")
        self.assertTrue(np.allclose(a,b))
    def test_fit(self):
        p=self.params("resolution_shared")
        _,J,_=distribution(p,self.z,self.X,self.d,"resolution_shared")
        c=np.stack([self.rng.multinomial(100,v.ravel()).reshape(8,8) for v in J])
        f=fit(self.z,self.d,self.s,c,"resolution_shared")
        p,j=predict(self.z,self.d,self.s,f)
        self.assertTrue(np.allclose(j.sum(axis=1),p))
