import unittest
import numpy as np
import task_fusion_v1 as f
import task_fusion_eval_v1 as ev

class FusionTest(unittest.TestCase):
    def test_partial_identification(self):
        self.assertEqual(f.coarsened_binary_correctness(np.array([.5,.3,.2]),0),(.5,.5))
        self.assertEqual(f.binary_wrong_identity_bounds(.5,3)["each_wrong_rival_upper"],.5)
        self.assertEqual(f.binary_wrong_identity_bounds(.5,3)["each_wrong_rival_lower"],0.)
    def test_unlinked_task_abstains(self):
        for t in ("binary_correctness","pairwise_discrimination","binary_detection","similarity","contrast_threshold","reaction_time"):
            with self.assertRaisesRegex(ValueError,"ABSTAIN"):
                f.measurement_likelihood(t,1,.75)
    def test_no_wrong_identity_imputation(self):
        e=f.Evidence("collins","collins_radial_2024","nine_way_identification",("a","b","c"),np.array([[0.,.1,.5],[.1,0.,.9],[.5,.9,0.]]),[],2)
        x=f.Episode(0,0,(0,1,2),(0,1,0))
        p=f.predict(e,x,(0.,0.),2.)
        self.assertAlmostEqual(sum(p),1.)
        self.assertGreater(p[1],p[2])
        self.assertLess(ev.score(e,[x],(0.,0.),2.)["conditional_wrong_nll"],ev.score(e,[x],(0.,0.),0.)["conditional_wrong_nll"])
        with self.assertRaisesRegex(ValueError,"no observed wrong-choice"):
            f.fit_beta(e,[f.Episode(0,0,(0,1,2),(1,0,0))])
    def test_source_guard_and_hash(self):
        self.assertEqual(f.git_blob_sha(b"hello"),"b6fc4c620b67d95f953a5c1c1230aaab5db5a1b0")
        with self.assertRaises(ValueError):
            f.Evidence("german","deva","four_way",("a","b","c"),np.zeros((3,3)),[],2).validate()
    def test_permutation_repeat(self):
        e=f.Evidence("collins","collins_radial_2024","nine_way_identification",("a","b","c"),np.array([[0.,.1,.5],[.1,0.,.9],[.5,.9,0.]]),[],2)
        np.testing.assert_array_equal(f.shuffled_geometry(e),f.shuffled_geometry(e))
if __name__ == "__main__":
    unittest.main()
