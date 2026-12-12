import unittest
import numpy as np
from scipy.optimize import check_grad
from wyllie_temporal import response,mixture,mix_loss,direct_loss,fitted,prediction,folds,shuffled_distance,features
class TemporalTests(unittest.TestCase):
    def row(self):
        return {"Target":"0","Target Position":"8","RSVP_08":"LETTER_0","RSVP_09":"LETTER_9","RSVP_02":"LETTER_2","Response":"0","Accuracy":"1"}
    def test_response_roles(self):
        r=self.row()
        self.assertEqual(response(r,1),0)
        self.assertEqual(response(dict(r,Response="9",Accuracy="0"),1),1)
        self.assertEqual(response(dict(r,Response="3",Accuracy="0"),1),2)
        for bad in [dict(r,Response="2",Accuracy="0"),dict(r,Response="0",Accuracy="0"),dict(r,Response="",Accuracy="0")]:
            with self.assertRaises(ValueError):response(bad,1)
        with self.assertRaises(ValueError):response(dict(r,Response="3",Accuracy="0"),3)
    def test_four_choice_language(self):
        r=dict(self.row(),RSVP_09="LETTER_1",Response="3",Accuracy="0")
        with self.assertRaises(ValueError):response(r,1)
    def test_gradient_and_recovery(self):
        rng=np.random.default_rng(186)
        x=np.column_stack((np.ones(4000),rng.normal(size=4000)))
        z=np.column_stack((x,rng.normal(size=4000)))
        b=np.array([1.3,.35,-1.3,.45,.8])
        p=mixture(b,x,z)[0]
        self.assertTrue(np.allclose(p.sum(axis=1),1))
        self.assertLess(check_grad(lambda b:mix_loss(b,x,z,p)[0],lambda b:mix_loss(b,x,z,p)[1],b),.01)
        got=fitted(x,z,p,"binding_geometry",3)
        self.assertLess(np.max(abs(got-b)),.12)
        direct=np.array([.3,.5,.3,.2])
        self.assertLess(check_grad(lambda b:direct_loss(b,x,p,3)[0],lambda b:direct_loss(b,x,p,3)[1],direct),.01)
    def test_fold_partition(self):
        d=np.array([[r,r%5,t,u,0,0,0,8,0,0,0,0,0,0,0,-1] for r in range(10) for t in range(16) for u in range(16) if t!=u])
        seen=np.zeros(len(d),int)
        for tr,te in folds(d):seen[te]+=1
        self.assertTrue(np.all(seen==1))
    def test_shuffles(self):
        m=np.arange(256).reshape(16,16)
        s=shuffled_distance(m)
        self.assertEqual(sorted(m[:8,:8].ravel()),sorted(s[:8,:8].ravel()))
        self.assertFalse(np.array_equal(m,s))
