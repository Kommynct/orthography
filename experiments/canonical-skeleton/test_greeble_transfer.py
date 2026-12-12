import unittest
import hashlib
import copy
import numpy as np
from greeble_transfer import key, scores, fit, masks, stats, load_frozen_distances, MODELS
class TestTransfer(unittest.TestCase):
    def test_key(self):
        for raw in ("n","['n']","('n',)",'"n"'):
            self.assertEqual(key(raw),"n")
        self.assertIsNone(key("None"))
        self.assertIsNone(key("[]"))
        self.assertEqual(key("space"),"space")
        self.assertEqual(key("num_+"),"num_+")
        self.assertEqual(key("é"),"é")
        with self.assertRaises(ValueError):key("a b")
        with self.assertRaises(ValueError):key("['a','b']")
    def test_mass_and_gradient(self):
        d=np.array([[0.,1.,2.],[1.,0.,3.],[2.,3.,0.]])
        groups=[np.array([0,1]),np.array([2])]
        v=np.array([1.,-2.,-3.,-5.])
        p,j=scores(v,d,groups,3)
        self.assertTrue(np.allclose(np.exp(p).sum(1),1))
        self.assertGreater(p[0,0],p[0,1])
        z=lambda w:np.log(np.c_[(np.exp(-w[0]*d[:,0])+np.exp(-w[0]*d[:,1]))/3,np.exp(-w[0]*d[:,2])/3,*[np.full(3,np.exp(a)) for a in w[1:]]])
        for k in range(4):
            shift=np.eye(4)[k]*1e-5
            np.testing.assert_allclose(j[:,:,k],(z(v+shift)-z(v-shift))/2e-5,atol=1e-7)
        r=np.array([(g,t,t%2) for g in range(6) for t in range(3)])
        p,_=fit(r,d,groups,["a","b","space","other","omission"])
        self.assertTrue(np.allclose(np.exp(p).sum(1),1))
    def test_folds(self):
        f=np.repeat(np.arange(1,6),6)
        r=np.array([(a,b,0) for a in range(21) for b in range(30)])
        n=np.zeros(len(r),int)
        for a in range(3):
            for b in range(1,6):
                tr,te=masks(r,f,a,b)
                self.assertTrue(np.all(r[tr,0]%3!=a))
                self.assertTrue(np.all(f[r[tr,1]]!=b))
                n+=te
        self.assertTrue(np.all(n==1))
    def test_frozen_distance_integrity(self):
        table=[("stim",1,11,"n"),("stim2",1,12,"space")]
        classes=["n","space","other","omission"];correct=np.array([0,1])
        x=np.array([[0.,1.],[1.,0.]],dtype="<f8")
        proof={"distance_sha256":{k:hashlib.sha256(x.tobytes()).hexdigest() for k in MODELS}}
        a={"status":"PRESCORE_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,
           "original_prescore_blob":"2fdf7872d43b3860e96b6458ef03d52e5c0ebfb1",
           "target_ids":[11,12],"classes":classes,"correct_key":[0,1],"prescore":proof,
           "distances":{k:x.tolist() for k in MODELS},"prior_distance_hash_matches":{k:True for k in MODELS}}
        p={"prescore":proof}
        self.assertEqual(set(load_frozen_distances(a,p,table,classes,correct)),set(MODELS))
        bad=copy.deepcopy(a);bad["distances"]["learned"][0][1]=2.;bad["distances"]["learned"][1][0]=2.
        with self.assertRaises(ValueError):load_frozen_distances(bad,p,table,classes,correct)
        bad=copy.deepcopy(a);bad["protected_outcomes_read"]=True
        with self.assertRaises(ValueError):load_frozen_distances(bad,p,table,classes,correct)
if __name__=="__main__":unittest.main()
