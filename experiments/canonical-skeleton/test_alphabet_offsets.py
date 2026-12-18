import unittest
import numpy as np

import alphabet_offsets as z


class AlphabetTests(unittest.TestCase):
    def test_joint_contrast(self):
        q = z.inv
        blank = np.zeros((36,3,49))
        a = q.Basis()
        new,_ = q.fields(a,blank,mix_type=3)
        old,_ = q.fields(a,blank)
        self.assertEqual(len(np.unique(new,axis=0)),36)
        self.assertTrue(np.isfinite(new).all() and np.all(np.linalg.norm(new-old,axis=(1,2))>0))
        with self.assertRaises(ValueError):
            q.fields(a,new,mix_type=3)

    def test_offset_indexing(self):
        p = [np.array([[0.,0.],[3.,0.],[3.,4.+i],[1.,1.]]) for i in (0,1,2)]
        data = [p[(i+h)%3] for i in range(36) for h in range(9)]
        values,_,_,_,_,cost = z.score(data)
        self.assertEqual(values.shape,(630,9,9))
        self.assertEqual(cost["unique"],3)
        self.assertEqual(cost["hits"],321)
        self.assertGreater(values[0,1,0],.99999)
        self.assertGreater(values[0,0,2],.99999)
        self.assertLess(values[0,0,0],.99999)
        with self.assertRaises(ValueError):
            z.j.jr.parity(np.array([.74]),np.array([.74000001]))
