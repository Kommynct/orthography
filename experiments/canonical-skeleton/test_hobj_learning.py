import unittest
import numpy as np
from hobj_learning import state,fit_predict,split,score,K,NAMES,LEAD

class Learning(unittest.TestCase):
    def test_joint_encoding(self):
        self.assertEqual([state(x) for x in ("False","0","True","1.0","")],[0,0,1,1,2])
        with self.assertRaises(ValueError):state("unknown")
        self.assertEqual(state("True")*3+state("True"),4)
    def test_logistic(self):
        x=np.tile(np.arange(40,dtype=float),(16,1)).reshape(-1,1)
        y=np.where(x[:,0]<20,0,3)
        train=np.arange(320);test=np.arange(320,640)
        p,_=fit_predict(y,x,train,test);base,_=fit_predict(y,None,train,test)
        np.testing.assert_allclose(p.sum(axis=1),1)
        self.assertLess(-np.log(p[np.arange(len(test)),y[test]]).mean(),-np.log(base[np.arange(len(test)),y[test]]).mean())
    def test_crossed(self):
        w=np.repeat(np.arange(24),24);p=np.tile(np.arange(24),24)
        r=np.zeros((len(w),6),np.int32);r[:,1]=w
        folds=split({"records":r,"trial_pair":p,"worker_parity":w%2,"pair_parity":p%2})
        self.assertEqual(sum(len(te) for _,_,_,te in folds),len(w))
        for _,_,tr,te in folds:
            self.assertFalse(set(w[tr])&set(w[te]))
            self.assertFalse(set(p[tr])&set(p[te]))
    def test_scoring_joint(self):
        n=960;y=np.tile(np.arange(K),107)[:n]
        g={"records":np.zeros((n,6),np.int32),"trial_pair":np.arange(n)%2}
        g["records"][:,1]=np.arange(n)%8;g["records"][:,5]=np.tile([2,3,4],320)
        p=np.full((len(NAMES),n,K),1/K)
        result=score(p,y,g)
        self.assertFalse(result["developmental_admission"])
        self.assertAlmostEqual(result["models"][NAMES[LEAD]]["all"]["events"]["timeout_flag"]["actual"],np.mean(y%3==1))
