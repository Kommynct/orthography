import unittest
import numpy as np
from mooney_behavior import code,probabilities,score_joint,NAMES,LEAD,group_ci,folds

class Behavior(unittest.TestCase):
    def test_encoding(self):
        self.assertEqual([code(x) for x in ("0","0.0","1","1.0","")],[0,0,1,1,2])
        for x in ("NA","NaN","no","2","private"):
            with self.assertRaises(ValueError):code(x)
    def test_fit_and_prior(self):
        x=np.repeat(np.linspace(-2,2,40)[:,None],9,axis=1)
        c=np.tile(np.arange(40),20)
        y=np.where(c<20,0,4)
        tr=np.arange(400);te=np.arange(400,800)
        p,info=probabilities(y,x,c,tr,te,9)
        self.assertEqual(p.shape,(len(NAMES),400,9))
        np.testing.assert_allclose(p.sum(axis=-1),1)
        self.assertLess(-np.log(p[LEAD,np.arange(len(te)),y[te]]).mean(),-np.log(p[0,np.arange(len(te)),y[te]]).mean())
        self.assertTrue(np.all(p>0))
    def test_event_and_missing(self):
        n=120;y=np.tile(np.arange(9),14)[:n]
        p=np.full((len(NAMES),n,9),1/9)
        r=score_joint(p,y,np.arange(n)%10,np.arange(n)%10)
        self.assertEqual(r["state_counts"],np.bincount(y,minlength=9).tolist())
        self.assertFalse(r["developmental_admission"])
        self.assertAlmostEqual(r["models"][NAMES[LEAD]]["events"]["improvement"]["actual"],np.mean(y==1))
    def test_bootstrap(self):
        self.assertEqual(group_ci(np.ones(12),np.arange(12)%4,1),[1.,1.])
    def test_crossed_folds(self):
        n=24*24
        first=np.array([(0,i,reader,concept,0,0,0) for i,(reader,concept) in enumerate((r,c) for r in range(24) for c in range(24))])
        records=np.repeat(first,3,axis=0)
        records[:,4]=np.tile([0,1,2],n)
        tr=np.arange(n*3).reshape(n,3)
        r,c,f=folds({"records":records,"triplets":tr,"reader_parity":np.arange(24)%2,"concept_parity":np.arange(24)%2})
        self.assertEqual(sum(len(te) for _,_,_,te in f),n)
        for _,_,train,test in f:
            self.assertFalse(set(r[train])&set(r[test]))
            self.assertFalse(set(c[train])&set(c[test]))
