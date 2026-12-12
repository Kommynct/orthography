import unittest
import numpy as np
from loaiza_binding import (normalize_response, direct_loss, mixture_loss, mixture_parts, fitted,
                            predict, shuffle_ids, fold, metrics, recovery)

class BindingTests(unittest.TestCase):
    def test_choice_normalization(self):
        self.assertEqual(normalize_response("0",["1","0","0"],(0,1,2)),0)
        self.assertEqual(normalize_response("1",["0","1","0"],(0,1,2)),1)
        self.assertEqual(normalize_response("NA",["0","0","0"],(0,1,2)),3)
        with self.assertRaises(ValueError):normalize_response("4",["0","0","0"],(0,1,2))
        with self.assertRaises(ValueError):normalize_response("2",["1","0","0"],(0,1,2))
    def test_gradients(self):
        rng=np.random.default_rng(186);x=np.column_stack((np.ones(20),rng.normal(size=20)))
        points=rng.normal(size=(20,3,2));d=np.linalg.norm(points[:,:,None]-points[:,None,:],axis=3)
        y=np.eye(3)[rng.integers(0,3,20)]
        for fun,p in [(lambda a:direct_loss(a,x,d,y,True),np.array([.1,-.3,.2,.5,2.])),
                      (lambda a:mixture_loss(a,x,d,y,3),np.array([.1,-.3,.2,.5,2.])),
                      (lambda a:mixture_loss(a,x,d,y,2),np.array([.1,-.3,2.]))]:
            _,g=fun(p)
            numerical=[]
            for j in range(len(p)):
                shift=np.zeros_like(p);shift[j]=1e-5
                numerical.append((fun(p+shift)[0]-fun(p-shift)[0])/2e-5)
            np.testing.assert_allclose(g,numerical,rtol=1e-5,atol=1e-6)
    def test_probability_and_shuffle(self):
        x=np.ones((5,1));d=np.ones((5,3,3))
        for a in d:np.fill_diagonal(a,0)
        p,w,q,b=mixture_parts(x,d,np.array([0.,0.,2.]),3)
        np.testing.assert_allclose(p.sum(axis=1),1)
        self.assertTrue(np.all(p>0))
        p=shuffle_ids()
        self.assertEqual(len(set(p)),504)
        for i,j in enumerate(p):self.assertEqual(fold("loaiza-shape",i),fold("loaiza-shape",j))
    def test_recovery(self):
        self.assertTrue(recovery()["passed"])
if __name__=="__main__":unittest.main()
