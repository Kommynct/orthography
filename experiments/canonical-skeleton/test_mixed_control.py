import unittest

import numpy as np

import mixed_control as m


class MixedTests(unittest.TestCase):
    def test_protection_and_plateau(self):
        self.assertFalse(m.allowed((.9,3),(.8,4),True))
        self.assertFalse(m.allowed((.9,3),(.9,1),False))
        self.assertTrue(m.allowed((.9,3),(.9,1),True))
        self.assertFalse(m.allowed((.9,3),(.9,3),True))
        self.assertFalse(m.allowed((.9,3),(.9-m.EPS,3),False))
        self.assertFalse(m.allowed((.9,3),(.91,1),True))

    def test_required_width(self):
        target = (1,1,0,0)
        d = {m.START:(.9,3),target:(.7,0)}
        def width(plateau=False):
            return m.paths(d,(2,2,1,1),plateau)[1][target]["width"]
        self.assertEqual(width(),2)
        d[1,0,0,0] = (.9,1)
        self.assertEqual(width(),2)
        self.assertEqual(width(True),1)
        d[1,0,0,0] = (.8,1)
        self.assertEqual(width(),1)

    def test_temporary_option_and_row_turnover(self):
        target = (1,1,0,0)
        d = {m.START:(.99,7),(2,0,0,0):(.9,3),(2,1,0,0):(.8,5),target:(.7,0)}
        self.assertEqual(m.paths(d,(3,2,1,1),False)[1][target]["width"],2)
        d[2,1,0,0] = (.8,2)
        cert = m.paths(d,(3,2,1,1),False)[1][target]
        self.assertEqual((len(cert["path"]),cert["width"]),(4,1))
        del d[target]
        self.assertFalse(m.paths(d,(3,2,1,1),False)[1])

    def test_threshold_and_unequal_blocks(self):
        n = (3,2,1,1)
        data = [np.full((n[i],n[j],151),.74) for i,j in m.PAIRS]
        data[0][0,0,0] = .95
        data[0][1,0,1] = .8
        x = np.indices(n).reshape(4,-1).T
        p,f,b,a = m.evaluate(data,x)
        self.assertEqual(f.tolist(),[1,0,1,0,0,0])
        self.assertEqual(b.tolist(),[0,0,1,0,0,0])
        self.assertEqual(a.tolist(),[1,0,0,0,0,0])
        self.assertEqual(p[1],.74)
        for y in ([np.nan],[.74000001],[.739],[.74,.74]):
            with self.assertRaises(ValueError):
                m.parity([.74],y)
