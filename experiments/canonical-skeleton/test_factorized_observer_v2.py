"""Source-free numerical invariants; synthetic fixtures are not human evidence."""
import unittest
import numpy as np
import factorized_observer_v2 as v2


class FactorizedObserverTests(unittest.TestCase):
    def setUp(self):
        self.d = np.array([[0., .2, 1., 1.4],
                           [.2, 0., .8, 1.2],
                           [1., .8, 0., .3],
                           [1.4, 1.2, .3, 0.]])
        self.p = dict(error_intercept=0.,error_slope=3.,
                      rival_temperature=6.,wrong_guess=.02)

    def test_stochastic_and_conditional_factorization(self):
        x=v2.predict(self.d,**self.p)
        np.testing.assert_allclose(x["probabilities"].sum(axis=1),1,atol=1e-12)
        np.testing.assert_allclose(x["conditional_wrong"].sum(axis=1),1,atol=1e-12)
        np.testing.assert_allclose(np.diag(x["conditional_wrong"]),0)
        np.testing.assert_allclose(np.diag(x["probabilities"]),
                                   1-x["error_probability"])
        self.assertGreater(x["conditional_wrong"][0,1],
                           x["conditional_wrong"][0,3])

    def test_no_global_uniform_wrong_floor(self):
        x=v2.predict(self.d,**self.p)
        self.assertGreater(x["conditional_wrong"][0,1],.7)
        self.assertLess(x["conditional_wrong"][0,3],.05)

    def test_absolute_risk_separate_from_rival_distribution(self):
        a=v2.predict(self.d,**self.p)
        b=v2.predict(self.d,**{**self.p,"error_intercept":-3.})
        np.testing.assert_allclose(a["conditional_wrong"],b["conditional_wrong"])
        self.assertTrue(np.all(b["error_probability"]<a["error_probability"]))

    def test_label_permutation_equivariance(self):
        order=np.array([3,1,0,2])
        a=v2.predict(self.d,**self.p)
        b=v2.predict(self.d[np.ix_(order,order)],**self.p)
        np.testing.assert_allclose(a["probabilities"][np.ix_(order,order)],
                                   b["probabilities"],atol=1e-12)

    def test_equal_rivals_uniform_and_guess_boundary(self):
        x=v2.predict(np.ones((4,4))-np.eye(4),**self.p)
        np.testing.assert_allclose(x["conditional_wrong"][0,1:],np.full(3,1/3))
        y=v2.predict(self.d,**{**self.p,"wrong_guess":1.})
        np.testing.assert_allclose(y["conditional_wrong"][0,1:],np.full(3,1/3))

    def test_rejects_invalid(self):
        for param,value in [("error_intercept",float("nan")),
                            ("error_slope",-1),("rival_temperature",-2),
                            ("wrong_guess",1.1)]:
            with self.subTest(param=param),self.assertRaises(ValueError):
                v2.predict(self.d,**{**self.p,param:value})
        for invalid in (self.d[:2,:2],self.d+np.eye(4),
                        np.array([[0.,1.],[2.,0.]])):
            with self.assertRaises(ValueError):
                v2.predict(invalid,**self.p)


if __name__=="__main__":
    unittest.main()
