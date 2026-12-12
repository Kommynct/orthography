import unittest
import numpy as np
from fumpered_choice import schedule,folds,probabilities,fit,responses
def toy():
    a=np.full((896,6),np.nan)
    rows=np.array([[b*8+t+1,b*8+t+1,b+1,t+1] for b in range(7) for t in range(8)])
    a[:,:4]=np.tile(rows,(16,1))
    return a
class Choice(unittest.TestCase):
    def test_sealed_schedule(self):
        a=toy();r,s=schedule(a)
        self.assertTrue(r["valid"]);self.assertFalse(r["human_response_values_interpreted"])
        count=np.zeros(896,int)
        for _,_,tr,te in folds(s):
            self.assertEqual(len(tr),384);self.assertEqual(len(te),64)
            self.assertEqual(len(set(s[tr,0])&set(s[te,0])),0)
            self.assertEqual(len(set(s[tr,1])&set(s[te,1])),0)
            count[te]+=1
        np.testing.assert_array_equal(count,1)
    def test_bad_design(self):
        a=toy();a[0,2]=2
        self.assertFalse(schedule(a)[0]["valid"])
    def test_grid(self):
        d=np.tile(np.eye(8)*0+1,(7,1));d[np.arange(56),np.arange(56)%8]=0
        grid=probabilities(d)
        v,p=fit(grid,np.arange(56),np.arange(56)%8)
        self.assertTrue(np.allclose(v.sum(axis=1),1))
        self.assertLess(p["training_nll"],.01)
    def test_response(self):
        a=toy();_,s=schedule(a)
        a[0,4:6]=1,1
        np.testing.assert_array_equal(responses(a,np.array([0]),s),[0])
        with self.assertRaises(ValueError):responses(a,np.array([1]),s)
