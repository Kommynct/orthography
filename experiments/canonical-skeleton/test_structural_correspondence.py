import unittest
import numpy as np
from structural_correspondence import describe, correspondence, matrix

def shape():
    a=np.zeros((64,64))
    a[15:43,20:25]=1
    a[37:43,20:40]=1
    return a

class Structural(unittest.TestCase):
    def test_translation(self):
        a=shape()
        b=np.roll(np.roll(a,5,axis=0),7,axis=1)
        self.assertLess(max(correspondence(describe(a),describe(b))),1e-12)
    def test_reflection_orientation(self):
        a=describe(shape())
        b=describe(shape()[:,::-1])
        self.assertGreater(correspondence(a,b)[0],.01)
    def test_matrix_and_identity(self):
        a=shape()
        names,d=matrix({"a":a,"b":a.copy(),"c":a.T})
        self.assertEqual(names,["a","b","c"])
        np.testing.assert_array_equal(d,d.transpose(0,2,1))
        np.testing.assert_array_equal(d[:,0,1],0)
        self.assertGreater(d[0,0,2],0)
        self.assertTrue(np.isfinite(d).all())
        self.assertTrue(((d>=0)&(d<=1)).all())
    def test_clipping_and_empty(self):
        for a in (np.zeros((64,64)),np.ones((64,64)),np.roll(shape(),-15,axis=0)):
            with self.assertRaises(ValueError):
                describe(a)
    def test_new_contour_amount(self):
        a=shape()
        b=a.copy();b[10:15,40:45]=1
        self.assertGreater(correspondence(describe(a),describe(b))[1],0)
    def test_symmetric_unequal_count(self):
        a=np.zeros((64,64));a[20:25,20:25]=1
        b=shape()
        np.testing.assert_allclose(correspondence(describe(a),describe(b)),
                                   correspondence(describe(b),describe(a)),atol=1e-12)

if __name__=="__main__":
    unittest.main()
