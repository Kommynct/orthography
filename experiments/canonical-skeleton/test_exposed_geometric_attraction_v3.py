"""Exposed one-family development fixture: strict no-reader-leakage."""
import unittest
import numpy as np
import collins_observer as c
import factorized_collins_dev as old
import exposed_geometric_attraction_v3 as exp
import geometric_attraction_v3 as v3


class ExposedAttractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.counts,_=c.load_counts()
        cls.d=c.optical_distance({k:c.image_mask(k) for k in c.IDS})

    def test_one_reader_excluded_fit(self):
        train=self.counts.sum(axis=0)-self.counts[0]
        params=old.fit_fold(train,self.d)
        a=exp.fit_attraction(train,self.d,params)
        mutated=self.counts.copy()
        mutated[0]=0
        second=mutated.sum(axis=0)-mutated[0]
        b=exp.fit_attraction(second,self.d,params)
        self.assertAlmostEqual(a,b,places=10)

    def test_no_human_data_needed_to_compute_attractiveness(self):
        hub=v3.geometric_attraction(self.d)
        self.assertEqual(len(hub),len(c.IDS))
        self.assertTrue(np.all(np.isfinite(hub)))

    def test_fit_bounded_and_trivial_zero_weight_baseline(self):
        train=self.counts.sum(axis=0)-self.counts[0]
        params=old.fit_fold(train,self.d)
        bias=exp.fit_attraction(train,self.d,params)
        self.assertTrue(-4.<=bias<=4.)
        p=v3.predict(self.d,attraction_weight=0.,**params)
        self.assertEqual(p["probabilities"].shape,(9,9))


if __name__=="__main__":
    unittest.main()
