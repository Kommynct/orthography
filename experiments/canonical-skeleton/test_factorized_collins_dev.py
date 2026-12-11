"""Collins exposed-data tests; no unseen-family qualification."""
import unittest

import numpy as np

import collins_observer as collins
import factorized_collins_dev as dev


class V2CollinsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.counts,cls.meta=collins.load_counts()
        cls.d=collins.optical_distance({k:collins.image_mask(k,side=128)
                                       for k in collins.IDS})

    def test_exact_human_counts_and_fixed_source_hash(self):
        self.assertEqual(self.meta["wrong_selections"],8732)
        self.assertEqual(self.meta["recorded_responses"],15679)
        self.assertEqual(self.meta["omissions"],161)
        self.assertEqual(len(dev.EXPECTED_COUNTS_SHA256),64)

    def test_fit_finite_and_probability_normalization(self):
        p=dev.fit_fold(self.counts.sum(axis=0)-self.counts[0],self.d)
        import factorized_observer_v2 as model
        r=model.predict(self.d,**p)
        self.assertTrue(np.all(np.isfinite(r["probabilities"])))
        np.testing.assert_allclose(r["probabilities"].sum(axis=1),np.ones(9),
                                   atol=1.e-12)
        self.assertTrue(0<=p["wrong_guess"]<=.95)

    def test_leave_reader_out_ignores_own_data(self):
        train=self.counts.sum(axis=0)-self.counts[0]
        fit1=dev.fit_fold(train,self.d)
        mutated=self.counts.copy()
        mutated[0,:,:]=0
        train2=mutated.sum(axis=0)-mutated[0]
        fit2=dev.fit_fold(train2,self.d)
        for field in fit1:
            self.assertAlmostEqual(fit1[field],fit2[field],places=10)

    def test_decomposition_baseline_is_uniform_conditional_wrong(self):
        train=self.counts.sum(axis=0)-self.counts[0]
        p=dev.fit_fold(train,self.d)
        import factorized_observer_v2 as model
        r=model.predict(self.d,error_intercept=p["error_intercept"],
                        error_slope=p["error_slope"],
                        rival_temperature=0,wrong_guess=0)
        np.testing.assert_allclose(r["conditional_wrong"][0,1:],
                                   np.full(8,1/8),atol=1e-12)


if __name__=="__main__":
    unittest.main()
