import unittest
from fractions import Fraction as F
import numpy as np
import structural_identity_math as f

class Tests(unittest.TestCase):
    def test_mask_exact_straight_subdivision(self):
        a=np.zeros((8,8),bool);a[2,1:5]=True
        b=np.zeros((12,12),bool);b[2:9,4]=True
        self.assertEqual(f.mask_orbit(a,{}).key,f.mask_orbit(b,{}).key)
        self.assertTrue(f.orbit.witness(f.mask_orbit(a,{}),f.mask_orbit(b,{}))["equivalent"])

    def test_rational_cubic_affine_commutes_with_sampling(self):
        cp=[(0,0),(2,5),(5,-1),(8,3)]
        a=f.cubic_points(cp);M=((F(2),F(3)),(F(-1),F(4)));t=(F(3,7),F(-2))
        b=f.cubic_points([f.orbit.add(f.orbit.mv(M,p),t) for p in cp])
        self.assertEqual(b,f.orbit.transformed(a,M,t))
        self.assertTrue(f.orbit.witness(f.orbit.canonical(a),f.orbit.canonical(b))["equivalent"])

if __name__=="__main__":unittest.main()
