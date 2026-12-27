"""Exact pathway controls. No candidate search or challenge measurements."""
from fractions import Fraction as F
import unittest

import numpy as np

from adaptive_axes import invariant, moments, certificate
from feasibility_observations import q


def path(*arcs):
    return [tuple((F(x),F(y)) for x,y in c) for c in arcs]


def apply(g,m,t):
    return path(*[[(m[0]*x+m[1]*y+t[0],m[2]*x+m[3]*y+t[1]) for x,y in c] for c in g])


class AxisTests(unittest.TestCase):
    def test_known_integrals_and_reversal(self):
        corners = [(0,0),(3,0),(3,2),(0,2),(0,0)]
        rectangle = path(*zip(corners,corners[1:]))
        expected = (6,9,6,18,9,8)
        self.assertEqual(moments(rectangle),expected)
        self.assertEqual(moments(rectangle,True),expected)
        self.assertEqual(invariant(rectangle),("area","1/144","0"))
        self.assertEqual(invariant(rectangle),invariant(rectangle[1:]+rectangle[:1],True))
        self.assertEqual(invariant(rectangle),invariant([c[::-1] for c in rectangle[::-1]]))

    def test_open_and_signed_under_composition(self):
        base = path([(0,0),(1,2),(2,1),(4,0)])
        # Rotation after an orientation-reversing shear with independent scales.
        m = (0,-2,-3,1)
        moved = apply(base,m,(11,-7))
        inverse = (F(-1,6),F(-1,3),F(-1,2),0)
        undo = apply(moved,inverse,(F(-1,2),F(11,2)))
        self.assertEqual(base,undo)
        self.assertEqual(invariant(base),invariant(moved,True))
        self.assertEqual(invariant(base),invariant([moved[0][::-1]]))
        shear = apply(base,(2,1,0,F(1,2**50)),(9,4))
        self.assertEqual(invariant(shear),invariant(base))
        self.assertEqual(moments(shear),moments(shear,True))
        self.assertNotEqual(invariant(base),invariant(path([(0,0),(1,2),(2,2),(4,0)])))
        self.assertEqual(invariant(path([(0,0),(1,-1),(2,1),(3,0)])),("zero",))
        self.assertEqual(invariant(path([(1,2),(2,4),(3,6),(5,10)])),("zero",))

    def test_exact_subdivision_and_contact(self):
        s = q.joint_empty()[0].insert([[6,12],[9,9],[12,9],[18,12]],[1.,1.])[0]
        sub,_ = s.split(0,.5)
        a,why = certificate(s.graph)
        self.assertEqual(why,[])
        self.assertEqual(certificate(sub.graph,True),(a,[]))
        self.assertEqual(certificate(s.graph,True),(a,[]))
        cross = s.insert(q.c.line([12,6],[12,18]),[1.,1.])[0]
        self.assertIsNone(certificate(cross.graph)[0])

    def test_junction_invariance_and_distinct_dependence(self):
        def rays(end):
            state = q.joint_empty()[0]
            for tip in ([12,6],[6,15],end):
                state,_ = state.insert(q.c.line([12,12],tip),[1.,1.],
                              (0 if state.graph.edges else None,None))
            return state
        a,b = rays([18,15]),rays([18,18])
        key,issues = certificate(a.graph)
        self.assertFalse(issues)
        sub,_ = a.split(2,.5)
        self.assertEqual((key,[]),certificate(sub.graph,True))
        self.assertNotEqual(key,certificate(b.graph)[0])


if __name__=="__main__":
    unittest.main()
