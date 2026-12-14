import unittest
import numpy as np
from joint_inverse_core import FieldBasis, Problem, collective_birth, numerical_controls


class Tests(unittest.TestCase):
    def test_exact_empty_and_continuous_basis(self):
        b=FieldBasis(22,3,24)
        a=b.empty(3)
        for q in a:
            self.assertTrue(np.all(b.field(q)<0))
            ink,J=b.ink(q)
            self.assertFalse(ink.any())
            self.assertFalse(J.any())
        self.assertEqual(b.field(np.ones(b.d),np.array([11.,0.])), -1.)
        self.assertEqual(b.field(np.ones(b.d),np.array([20.,0.])), -1.)
        q=np.arange(b.d)/10
        other,p=b.lift(q,6)
        points=np.array([[.27,4.1],[-4.11,.4],[2.3,-1.1]])
        np.testing.assert_allclose(b.field(q,points),other.field(p,points),atol=1e-13)

    def test_simultaneous_birth(self):
        b=FieldBasis(22,3,24)
        a,trace=collective_birth(b,b.empty(3))
        self.assertEqual(trace["empty_identities"],3)
        self.assertEqual(trace["accepted_joint_transactions"],1)
        self.assertLess(trace["first_order_nuisance_max"],1e-10)
        distances=np.asarray(trace["tangent_pair_distances"])
        self.assertGreater(distances.min(),0.)
        np.testing.assert_allclose(distances,distances[0],rtol=1e-8)
        self.assertTrue(all(np.any(b.field(q)>0) for q in a))
        with self.assertRaises(ValueError):
            collective_birth(b,a)

    def test_full_derivatives_including_context(self):
        b=FieldBasis(18,3,24)
        a,_=collective_birth(b,b.empty(3))
        p=Problem(b,3,contexts=((0,1,2),(1,1,0)),sizes=(18,),attenuation=True)
        base=p.linearize(a.ravel())
        # Deterministic direction changes ALL identity coefficients.
        v=np.sin(np.arange(a.size)+.3)
        v/=np.linalg.norm(v)
        eps=1e-5
        plus=p.evaluate(a.ravel()+eps*v)
        minus=p.evaluate(a.ravel()-eps*v)
        for family,jac in (("primary",base.primary_jac),("guards",base.guard_jac)):
            self.assertEqual(set(jac),set(getattr(plus,family)))
            for k,j in jac.items():
                fd=(getattr(plus,family)[k]-getattr(minus,family)[k])/(2*eps)
                self.assertAlmostEqual(float(j@v),fd,delta=2e-6,msg=k)
        self.assertIn("context/0/swap_left",base.guard_jac)
        self.assertIn("context/0/omit_center",base.guard_jac)
        self.assertIn("context/0/substitute/0",base.guard_jac)
        # One context alternative may involve a rival at multiple positions.
        self.assertEqual(len(base.value.primary),15)
        self.assertTrue(np.any(base.guard_jac["context/0/swap_left"][:b.d]))

    def test_exact_joint_transaction(self):
        r=numerical_controls()
        self.assertEqual(r["primary_rows"],45)
        self.assertEqual(r["guard_violations_after"],[])
        self.assertEqual(len(r["identity_parameter_changes"]),3)
        if r["accepted"]:
            self.assertLess(r["worst_primary_after"],r["worst_primary_before"])
            self.assertGreaterEqual(sum(q>1e-10 for q in r["identity_parameter_changes"]),2)
        else:
            self.assertEqual(r["worst_primary_before"],r["worst_primary_after"])
            self.assertEqual(r["identity_parameter_changes"],[0.,0.,0.])


if __name__=="__main__":
    unittest.main()
