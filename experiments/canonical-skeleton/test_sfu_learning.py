import unittest
import numpy as np
from sfu_learning import prequential,PAIR,LOCAL,PERM,MODELS,response_map,fit

class LearningTests(unittest.TestCase):
    def test_partition_domain(self):
        self.assertEqual(PAIR.shape,(3,8))
        self.assertEqual(LOCAL.shape,(6,8))
        self.assertEqual(len(set(PERM)),8)
        self.assertTrue(all(len(set(a))==4 for a in np.r_[PAIR,LOCAL]))
    def test_no_label_leakage(self):
        x=np.arange(8).repeat(4);y=x//2
        for model in MODELS:
            p,_=prequential(x,y,model)
            y2=y.copy();y2[9:]=(y2[9:]+1)%4
            q,_=prequential(x,y2,model)
            self.assertTrue(np.array_equal(p[:10],q[:10]))
            self.assertTrue(np.allclose(p.sum(axis=1),1))
            self.assertTrue(np.allclose(p[0],.25))
    def test_hierarchical_learning(self):
        x=np.tile(np.arange(8),18);y=np.array([0,0,1,1,2,3,2,3])[x]
        p,w=prequential(x,y,"joint_rule")
        self.assertGreater(w[-1],.99)
        self.assertGreater(p[-24:][np.arange(24),y[-24:]].mean(),.9)
    def test_global_learning(self):
        x=np.tile(np.arange(8),18);y=x//2
        p,w=prequential(x,y,"joint_rule")
        self.assertLess(w[-1],.01)
        self.assertGreater(p[-24:][np.arange(24),y[-24:]].mean(),.9)
    def test_response_calibration(self):
        d=np.array([[i//144,i//144%5,i%144+1,1+(i//144%2)*8,i%8,i%4,i%4] for i in range(720)])
        p=np.full((720,4),.1);p[np.arange(720),d[:,5]]=.7
        b=fit(p,d);q=response_map(p,d,b)
        self.assertTrue(np.allclose(q.sum(axis=1),1))
        self.assertTrue(np.all(q>0))
