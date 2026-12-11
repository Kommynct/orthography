import unittest
import numpy as np
from learned_ambiguity import init,loss_grad,fit,predict,features,views

class LearnedAmbiguity(unittest.TestCase):
    def test_gradient(self):
        rng=np.random.default_rng(1)
        x=rng.normal(size=(5,4))
        y=np.eye(11)[[1,2,3,4,10]]; u=rng.random((5,2)); clean=np.array([1,0,1,0,0],bool)
        p=[v.astype(float) for v in init(4,1,3)]
        _,g=loss_grad(p,x,y,u,clean,True)
        for i,ix in [(0,(1,2)),(1,(2,)),(2,(1,11)),(3,(4,))]:
            old=p[i][ix]; p[i][ix]=old+1e-5
            a,_=loss_grad(p,x,y,u,clean,True)
            p[i][ix]=old-1e-5
            b,_=loss_grad(p,x,y,u,clean,True); p[i][ix]=old
            self.assertAlmostEqual((a-b)/2e-5,g[i][ix],places=5)
    def test_seed_and_views(self):
        x=np.zeros((8,28,28),np.float32); x[:,8:20,8:20]=1
        a=views(x,2); b=views(x,2)
        self.assertEqual(a.shape,(24,196))
        np.testing.assert_array_equal(a,b)
        y=np.eye(11)[np.arange(8)]; u=np.zeros((8,2)); c=np.ones(8,bool)
        f=features(x)
        m=fit(f,y,u,c,True,4,epochs=2,width=4)
        n=fit(f,y,u,c,True,4,epochs=2,width=4)
        np.testing.assert_array_equal(predict(m,f),predict(n,f))
        self.assertEqual(predict(m,f).shape,(8,13))
