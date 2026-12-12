import unittest
import numpy as np
from vcs_metric import split, normal, train_metric, logistic, memory_fit, B, ci
class TestMetric(unittest.TestCase):
    def test_split(self):
        x=np.array([(r,a,b,0) for r in range(6) for a in range(9,360,10) for b in range(9,360,10) if a<b])
        n=np.zeros(len(x),int)
        for r in range(3):
            for k in range(4):
                tr,te=split(x,r,k,True)
                self.assertTrue(np.all((x[tr,1]//10)%4!=k))
                self.assertTrue(np.all((x[tr,2]//10)%4!=k))
                n+=te
        self.assertTrue(np.all(n==1))
    def test_metric(self):
        f=np.random.default_rng(1).normal(size=(360,6))
        x=np.array([(r,a,b,int(abs(a-b)<30)) for r in range(3) for a in range(9,100,10) for b in range(a+10,100,10)])
        d=train_metric(f,x)
        self.assertTrue(np.allclose(d,d.T))
        self.assertTrue(np.allclose(d.diagonal(),0))
        p=logistic(x,x,d)
        self.assertTrue(np.all((p>0)&(p<1)))
    def test_memory(self):
        x=np.array([(r,t,t if r%2 else (t+1)%360,s,k) for r in range(4) for t in (9,19) for s in (0,80) for k in (0,1)])
        a=np.arange(360);d=np.minimum(abs(a[:,None]-a),360-abs(a[:,None]-a))/90
        p=memory_fit(x,x,d)
        self.assertTrue(np.allclose(p.sum(axis=1),1))
        self.assertEqual(B[359],35)
        self.assertEqual(B[4],35)
    def test_bootstrap(self):
        self.assertEqual(ci(np.array([0,0,1,1]),np.ones(4),np.zeros(4)),[1.,1.])
if __name__=="__main__":unittest.main()
