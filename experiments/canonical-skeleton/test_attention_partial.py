import itertools,unittest
import numpy as np
from scipy.special import expit
from attention_partial import glimpse,parse_set,set_likelihood,masked_geometry

class PartialEvidence(unittest.TestCase):
    def test_set(self):
        letters="ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        for s in ("AB","A, B","['A', 'B']","{A,B}"):
            self.assertEqual(np.flatnonzero(parse_set(s,letters)).tolist(),[0,1])
        for s in ("","A,A","a","A1"):
            with self.assertRaises(ValueError): parse_set(s,letters)
    def test_patch(self):
        self.assertEqual(glimpse("1","1").sum(),9)
        self.assertEqual(glimpse("13","14").sum(),25)
        self.assertTrue(glimpse("25","27").reshape(25,27)[24,26])
        with self.assertRaises(ValueError): glimpse("26","25")
    def test_nonempty_and_final(self):
        z=np.array([[.2,-.7]])
        probs=[]
        for a,b in ((0,1),(1,0),(1,1)):
            o=np.array([[a,b]],bool)
            loss,grad,marg=set_likelihood(z,o,np.array([0]),np.array([False]))
            probs.append(np.exp(-loss[0]))
            for k in range(2):
                zp=z.copy(); zp[0,k]+=1e-5
                zm=z.copy(); zm[0,k]-=1e-5
                num=(set_likelihood(zp,o,np.array([0]),np.array([False]))[0]-set_likelihood(zm,o,np.array([0]),np.array([False]))[0])/(2e-5)
                self.assertAlmostEqual(num[0],grad[0,k],places=5)
        self.assertAlmostEqual(sum(probs),1.)
        loss,grad,marg=set_likelihood(z,np.array([[True,False]]),np.array([0]),np.array([True]))
        self.assertAlmostEqual(grad[0,0],0.)
        self.assertAlmostEqual(marg[0,0],1.)
        self.assertAlmostEqual(np.exp(-loss[0]),1-expit(z[0,1]))
    def test_hidden_pixels_and_held_templates(self):
        # Two training exemplars per class plus one held stimulus; changing an
        # unrevealed held pixel cannot affect centroid/exemplar evidence.
        imgs=np.zeros((53,675),np.float32)
        labs=np.r_[np.repeat(np.arange(26),2),0]
        mask=np.zeros((1,675),bool); mask[0,0]=True
        data={"images":imgs,"labels":labs,"stim":np.array([52]),"mask":mask,"new":mask,"prev":np.zeros((1,26),bool)}
        train=np.arange(53)<52
        a,b,_=masked_geometry(data,train)
        imgs[52,500]=1
        c,d,_=masked_geometry(data,train)
        np.testing.assert_array_equal(a,c); np.testing.assert_array_equal(b,d)
