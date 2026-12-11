"""Unit tests independent of all protected or human source downloads."""
import unittest
import numpy as np

import task_fusion_v1 as v1
import task_fusion_transfer_v2 as v2


def toy():
    d=np.array([[0.,.2,.7],[.2,0.,.9],[.7,.9,0.]])
    rows=[
        v1.Episode(0,0,(0,1,2),(0,1,0),1),
        v1.Episode(0,1,(0,1,2),(0,0,1),1),
        v1.Episode(1,0,(0,1,2),(1,0,0),1),
        v1.Episode(1,2,(0,1,2),(1,0,0),1),
    ]
    return v1.Evidence("collins","collins_radial_2024","nine_way_identification",
                       ("a","b","c"),d,rows,2)


class TransferTests(unittest.TestCase):
    def test_geometry_only_scale_and_magnification_invariance(self):
        e=toy()
        a=v2.source_scale(e)
        f=v2.rival_features(e,e.episodes[0],"iqr",a["scale"])
        e.distances*=17.
        b=v2.source_scale(e)
        g=v2.rival_features(e,e.episodes[0],"iqr",b["scale"])
        self.assertAlmostEqual(a["scale"]*17.,b["scale"])
        np.testing.assert_allclose(f,g,rtol=1e-10,atol=1e-10)
        self.assertTrue(a["geometry_only"])

    def test_never_read_actual_choice_for_source_scale(self):
        e=toy()
        old=v2.source_scale(e)
        item=e.episodes[0]
        e.episodes[0]=v1.Episode(item.reader,item.target,item.offered,(1,0,0),1)
        self.assertEqual(v2.source_scale(e),old)
        self.assertEqual(v2.rival_features(e,item,"iqr",old["scale"]).tolist(),
                         v2.rival_features(e,e.episodes[0],"iqr",old["scale"]).tolist())

    def test_rank_ties_and_permutation(self):
        e=toy()
        e.distances[0,1]=e.distances[1,0]=.7
        e.distances[0,2]=e.distances[2,0]=.7
        mid=v2.rival_features(e,e.episodes[0],"rank",1.)
        np.testing.assert_allclose(mid,[.5,.5])
        x=v1.Episode(0,0,(0,2,1),(0,0,1))
        np.testing.assert_allclose(v2.rival_features(e,x,"rank",1.),[.5,.5])

    def test_raw_matches_v1_loss_and_fit(self):
        e=toy()
        terms=v2._terms(e,e.episodes,"raw",1.)
        b1=v1.fit_beta(e,e.episodes)
        b2=v2.fit_beta(terms)
        self.assertAlmostEqual(b1,b2,places=4)
        self.assertAlmostEqual(v1.rival_nll(e,e.episodes,1.5),
                               v2._loss(terms,1.5),places=10)

    def test_partial_tasks_no_implicit_wrong_label(self):
        e=toy()
        risk=(0.,0.)
        p=v2.conditional_predict(e,e.episodes[0],risk,2.,"raw",1.)
        self.assertAlmostEqual(p.sum(),1.)
        self.assertAlmostEqual(p[0],.5)
        self.assertGreater(p[1],p[2])
        s=v2.Accumulator(e)
        for x in e.episodes:
            s.observe(x,v2.conditional_predict(e,x,risk,2.,"raw",1.),.1)
        m=s.summary()
        self.assertEqual(m["wrong"],3)
        self.assertEqual(m["responses"],4)
        self.assertIsNone(m["tail"]["top10_recall"])

    def test_omissions_explicit_and_not_wrong(self):
        x=v1.Episode(0,0,(0,1,2),(2,0,0),3)
        self.assertEqual(x.wrong,0)
        self.assertAlmostEqual(v2.omission_from_train([x]),.375)
        e=toy()
        z=v2.Accumulator(e)
        z.observe(x,np.array([.7,.2,.1]),.375)
        self.assertEqual(z.omitted,1)
        self.assertEqual(z.observed[(0,1)],0)

    def test_equal_family_likelihood_does_not_relabel(self):
        a=((np.array([0.,1.]),np.array([1.,0.]),1,0.),)
        b=((np.array([0.,1.]),np.array([0.,1.]),1,1.),)
        self.assertGreater(v2._loss(b,3.),v2._loss(b,1.))
        self.assertLess(v2._loss(a,3.),v2._loss(a,1.))
        shared=v2.shared_beta(a,b,equal_family=True)
        self.assertTrue(0<=shared<=v2.BETA_LIMIT)
        self.assertEqual(v2.shared_beta(a,b),v2.shared_beta(a,b))

    def test_degenerate_distance_abstention(self):
        e=toy()
        e.distances=np.ones((3,3))-np.eye(3)
        with self.assertRaisesRegex(ValueError,"ABSTAIN"):
            v2.source_scale(e)

    def test_reader_level_ci_no_new_source_claim(self):
        e=toy()
        a=v2.Accumulator(e)
        b=v2.Accumulator(e)
        for x in e.episodes:
            p=v2.conditional_predict(e,x,(0.,0.),2.,"raw",1.)
            a.observe(x,p,.1)
            b.observe(x,p,.1)
        ci=v2.reader_bootstrap(a,b)
        self.assertEqual(ci["full_nll_delta_ci95"],[0.,0.])
        self.assertEqual(ci["conditional_wrong_nll_delta_ci95"],[0.,0.])
        self.assertIn("never new source families",ci["interval_scope"])

    def test_protected_sources_not_registered(self):
        self.assertEqual(tuple(v2.SOURCE_ORDER),("collins","sable"))
        self.assertNotIn("german",v1.FAMILY)
        self.assertEqual(v2.MIN_PAIR_OPPORTUNITIES,10)


if __name__=="__main__":
    unittest.main()
