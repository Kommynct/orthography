"""Identity-neutral candidate tests; no human evidence."""
import unittest

import numpy as np

import factorized_observer_v2 as base
import geometric_attraction_v3 as v3


class GeometricAttractionTests(unittest.TestCase):
    def setUp(self):
        self.d=np.array([[0.,.2,1.,1.5],[.2,0.,.8,1.3],
                         [1.,.8,0.,.4],[1.5,1.3,.4,0.]])
        self.args=dict(error_intercept=.2,error_slope=2.,
                       rival_temperature=4.,wrong_guess=.03)

    def test_zero_weight_exactly_recovers_v2(self):
        x=v3.predict(self.d,attraction_weight=0,**self.args)
        y=base.predict(self.d,**self.args)
        np.testing.assert_array_equal(x["probabilities"],y["probabilities"])

    def test_attraction_depends_only_on_geometry(self):
        hub=v3.geometric_attraction(self.d)
        self.assertAlmostEqual(float(hub.mean()),0,places=12)
        self.assertAlmostEqual(float(np.std(hub)),1,places=12)
        self.assertGreater(float(hub[1]),float(hub[3]))
        self.assertTrue(np.all(np.isfinite(hub)))

    def test_positive_attraction_redirects_wrong_choices_not_errors(self):
        x=v3.predict(self.d,attraction_weight=0,**self.args)
        y=v3.predict(self.d,attraction_weight=2.,**self.args)
        np.testing.assert_allclose(np.diag(x["probabilities"]),
                                   np.diag(y["probabilities"]))
        np.testing.assert_allclose(y["probabilities"].sum(axis=1),np.ones(4))
        self.assertGreater(float(y["conditional_wrong"][0,1]),
                           float(x["conditional_wrong"][0,1]))

    def test_permutation_invariance(self):
        perm=[2,0,3,1]
        a=v3.predict(self.d,attraction_weight=1.6,**self.args)
        b=v3.predict(self.d[np.ix_(perm,perm)],
                     attraction_weight=1.6,**self.args)
        np.testing.assert_allclose(a["probabilities"][np.ix_(perm,perm)],
                                   b["probabilities"],atol=1e-12)
        np.testing.assert_allclose(a["attraction"][perm],b["attraction"])

    def test_identical_offdiagonal_distances_no_effect(self):
        d=np.ones((5,5))-np.eye(5)
        self.assertTrue(np.all(v3.geometric_attraction(d)==0))
        a=v3.predict(d,attraction_weight=2.5,**self.args)
        b=base.predict(d,**self.args)
        np.testing.assert_allclose(a["probabilities"],b["probabilities"])

    def test_invalid_input_and_coefficients(self):
        with self.assertRaises(ValueError):
            v3.predict(self.d,attraction_weight=float("nan"),**self.args)
        with self.assertRaises(ValueError):
            v3.geometric_attraction(np.ones((3,3)))


if __name__=="__main__":
    unittest.main()
