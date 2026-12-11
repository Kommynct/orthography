"""Identity-neutral pose-aware observer tests, separate from Collins outcome fits."""
import unittest

import numpy as np

import geometry_observer as g


class GeometryObserverTests(unittest.TestCase):
    @staticmethod
    def masks() -> dict[str, np.ndarray]:
        a=np.zeros((48,48),dtype=np.float32)
        b=a.copy()
        z=a.copy()
        a[10:39,24]=1
        b[24,10:39]=1
        for i in range(10,39):
            z[i,i]=1
        return {"vertical":a,"horizontal":b,"diagonal":z}

    def test_uses_registered_pose_without_rotational_equivalence(self):
        m=self.masks()
        d=g.optical_distances(m)
        self.assertEqual(d.shape,(3,3))
        self.assertTrue(np.allclose(d,d.T,atol=1e-12))
        self.assertTrue(np.allclose(np.diag(d),0,atol=1e-12))
        self.assertGreater(float(d[1,2]),0.1)  # horizontal vs vertical under alphabetical order

    def test_order_permutation_and_label_invariance(self):
        masks=self.masks()
        order=("vertical","diagonal","horizontal")
        dist=g.optical_distances(masks,labels=order)
        relabeled={key:masks[val] for key,val in
                   (("zeta","vertical"),("alpha","diagonal"),("mid","horizontal"))}
        np.testing.assert_allclose(
            dist,g.optical_distances(relabeled,labels=("zeta","alpha","mid")),
            rtol=0,atol=0)

    def test_accepts_arbitrary_offered_set_size(self):
        images={}
        for i in range(36):
            a=np.zeros((48,48),dtype=np.float32)
            a[1+(i//6)*7,1+(i%6)*7]=1.
            images[str(i)]=a
        d=g.optical_distances(images)
        self.assertEqual(d.shape,(36,36))
        p=g.choice_probabilities(d,2.4,.1)
        np.testing.assert_allclose(p.sum(axis=1),np.ones(36),atol=1e-12)
        self.assertTrue(np.all(np.isfinite(p)))

    def test_rejects_unregistered_and_missing_shapes(self):
        masks=self.masks()
        masks["horizontal"]=np.zeros((50,50),dtype=np.float32)
        with self.assertRaises(ValueError):
            g.optical_distances(masks)
        with self.assertRaises(ValueError):
            g.optical_distances({"one":np.zeros((6,6)),"two":np.ones((6,6))})
        a=np.ones((6,6),dtype=np.float32)
        with self.assertRaises(ValueError):
            g.optical_distances({"one":a,"two":a.copy()})
        with self.assertRaises(ValueError):
            g.optical_distances(self.masks(),labels=("vertical","diagonal"))

    def test_probability_prior_is_explicit_and_validated(self):
        d=np.ones((3,3))-np.eye(3)
        unbiased=g.choice_probabilities(d,2,0)
        self.assertTrue(np.allclose(unbiased.sum(axis=1),1))
        p=g.choice_probabilities(d,2,.2,response_prior=np.array([.1,.7,.2]),
                                 bias_weight=1)
        self.assertTrue(np.all(p>0))
        self.assertGreater(p[0,1],unbiased[0,1])
        for bad in (np.array([0,.5,.5]), np.array([.2,.2,.2])):
            with self.assertRaises(ValueError):
                g.choice_probabilities(d,2,.1,response_prior=bad,bias_weight=1)

    def test_lapse_and_beta_are_probabilities_not_arbitrary_scores(self):
        d=np.ones((3,3))-np.eye(3)
        np.testing.assert_allclose(g.choice_probabilities(d,0,0),np.full((3,3),1/3))
        np.testing.assert_allclose(g.choice_probabilities(d,1,1),np.full((3,3),1/3))
        for beta,lapse in ((-1,.1),(1,-.1),(1,1.5)):
            with self.assertRaises(ValueError):
                g.choice_probabilities(d,beta,lapse)


if __name__=="__main__":
    unittest.main()
