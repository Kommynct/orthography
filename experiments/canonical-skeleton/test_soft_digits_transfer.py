import unittest,json
import numpy as np
from soft_digits_transfer import composition,weighted_columns,geometric_weights,mix

class Ambiguity(unittest.TestCase):
    def test_composition_rejection(self):
        a=composition(json.dumps([0]*10+[1]))
        self.assertEqual(a[10],1)
        for v in ([.1]*10,[.2]*11,[-1]+[.2]*10):
            with self.assertRaises(ValueError): composition(v)
    def test_offered_weights_and_class_mass(self):
        y=np.eye(11)[np.arange(1,9)]
        e=np.arange(16,dtype=float).reshape(2,8)
        np.testing.assert_allclose(weighted_columns(e,y),e)
        # Duplicating all exemplars cannot change balanced class density.
        np.testing.assert_allclose(weighted_columns(np.tile(e,(1,2)),np.tile(y,(2,1))),e)
        # An unavailable class has no effect on restricted choices.
        z=np.vstack((y,np.eye(11)[10]))
        np.testing.assert_allclose(weighted_columns(np.column_stack((e,[100,100])),z),e)
    def test_mixture_and_geometry(self):
        x=np.zeros((40,28,28),dtype=np.float32)
        for i in range(40): x[i,i//8+5,i%8+5]=1
        ix,w=geometric_weights(x[:2],x)
        np.testing.assert_allclose(w.sum(axis=1),1,atol=1e-6)
        y=np.tile(np.eye(11)[1],(40,1))
        np.testing.assert_allclose(mix(ix,w,y),y[:2],atol=1e-6)
