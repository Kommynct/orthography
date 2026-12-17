import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import intervention_trace as b


class InterventionTests(unittest.TestCase):
    def test_comparison_domain(self):
        self.assertEqual(len(set(b.MATCHES)),48)
        for i,u,k,*_ in b.TESTS.values():
            self.assertIn((i,i,u,k),b.MATCHES)
        with TemporaryDirectory() as folder:
            points = [np.array([[1.,2.],[3.,4.],[2.,5.+n]]) for n in (0,1)]
            groups = [[dict(phases=[dict(points={ch:points[n] for ch in b.d.VIEWS})])
                       for i in range(4)] for n in (0,1)]
            path = Path(folder)/"pairs.npz"
            extra = [(0,0,0,1),(0,0,1,0)]
            table = b.j.measure(groups,[(0.,0.)],path,matched=extra)
            self.assertEqual(len(table),26)
            for key in extra:
                np.testing.assert_array_equal(table[key],table[0,1,0,1])
            with self.assertRaises(ValueError):
                b.j.measure(groups,[(0.,0.)],path,matched=[(0,1,0,1)])
            with self.assertRaises(ValueError):
                b.j.measure(groups,[(0.,0.)],path,matched=extra*2)

    def test_graph_and_support(self):
        rows = b.programs()
        attached,overlap = rows[8][0],rows[9][0]
        self.assertEqual([b.incidence(s.graph)["components"] for s in (attached,overlap)],[1,2])
        self.assertEqual([b.incidence(s.graph)["junctions"] for s in (attached,overlap)],[1,0])
        self.assertTrue(attached.region(.01).equals(overlap.region(.01)))
        self.assertEqual(b.v.curves.topology(overlap.region(.01)),(1,0))
        self.assertTrue(attached.delete([2]).region(.01).equals(rows[1][0].region(.01)))

    def test_intended_support(self):
        rows = b.programs()
        for name,(i,u,k,feature,lo,hi) in b.TESTS.items():
            with self.subTest(name=name):
                a,c = [b.probe(rows[n][i].region(.01),feature) for n in (u,k)]
                if feature == "area":
                    self.assertGreater(c,a)
                else:
                    self.assertEqual((a,c),(lo,hi))

    def test_no_chart_or_resolution_substitution(self):
        rows = b.programs()
        for row in rows:
            for s in row:
                self.assertEqual(b.f.wire(b.q.serial(b.f.restore(b.q.serial(s)))),b.f.wire(b.q.serial(s)))
                self.assertTrue(all(b.pa.resolution(max(r)) == 9 for _,r in b.a.curves(s.graph)))
        for i,s in enumerate(rows[0]):
            self.assertFalse(b.f.wire(b.q.serial(s)) == b.f.wire(b.q.serial(rows[4][i])))
            self.assertTrue(b.transpose(b.transpose(s)).region(.01).equals(s.region(.01)))

    def test_visible_incidence(self):
        mask = np.zeros((11,11),bool)
        mask[5,1:10] = True
        mask[1:6,5] = True
        def frame(p):
            return np.array(p[::-1],float)
        for sites,ok in (([(5,5)],True),([],False),([(1,1)],False)):
            obs = b.extracted(mask,frame,(0,0),(3,sites))
            self.assertEqual(obs["incidence"],ok)
        self.assertTrue(b.observe(mask,frame,(5.,1.)))
        self.assertFalse(b.observe(mask,frame,(1.,1.)))

    def test_first_loss_and_recovery(self):
        x = [dict(size=14,values=[False]*6,extraction=[{"incidence":True}]*2)]*27
        y = [dict(size=14,values=[True,False,True,True,True,True],extraction=x[0]["extraction"])]*27
        result = b.retention(x,y,(1.,1.),False,True,dict(envelopes_agree=True,export_agrees=True))
        self.assertEqual(result["first_miss"],{"filtered":27})
        self.assertEqual(result["counts"]["minimized"],27)
        self.assertFalse(result["retained"])


    def test_division_rejection(self):
        ring = b.programs()[0][2]
        cut = b.f.restore(b.q.serial(b.divided_counter(ring)))
        self.assertEqual(b.probe(cut.region(b.v.FINE_TOL),"topology"),(1,2))
        views = b.division_views(cut)
        self.assertEqual(len(views),9)
        self.assertTrue(any(np.count_nonzero(p["stages"][0][0]) < 2 for p in views[1:5]))
        self.assertEqual(b.j.w.materialize(cut,2,0,"C")["record"]["phase_error"],"degenerate 14/raw")
        self.assertTrue(all(np.count_nonzero(m)>=2 for p in b.division_views(ring)
                            for pair in p["stages"] for m in pair))
