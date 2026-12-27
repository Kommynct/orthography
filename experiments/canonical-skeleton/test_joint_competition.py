"""Controls for selection, isolated visibility and transport, without a start draw."""
import inspect
from itertools import product
from types import SimpleNamespace
import unittest

import numpy as np

import support_kernel as pure
from joint_competition import extend_order,preference,rank,shortlist
from tangent_transport import transport,a
import autonomous_free_geometry as q


class Competition(unittest.TestCase):
    def test_unmodified_physical_predicates(self):
        import branch_observations as branch
        import intervention_trace as trace
        import opportunity_observations as geom
        import response_audit as audit
        import subdivision_audit as views
        for mod,names in ((branch,"diagnose"),(trace,"incidence feature_mode observe extracted"),
                 (geom,"dot diff separate embedding"),(audit,"check"),(views,"optical")):
            for name in names.split():
                self.assertEqual(inspect.getsource(getattr(mod,name)),inspect.getsource(getattr(pure,name)))
        self.assertEqual(pure.STAGES,branch.STAGES)
        self.assertIs(pure.v,views.v)
        self.assertIs(pure.a,geom.a)
        self.assertIs(pure.q,trace.q)

    def test_transport_continuous_and_shared(self):
        s = q.joint_empty()[0]
        for i in range(4):
            s,_ = s.insert(q.c.line([6+3*i,12],[9+3*i,12]),[1.,1.],(i if i else None,None))
        straight = transport(s,0.,0.,0.,1.)
        np.testing.assert_allclose(s.graph.pack(),straight.graph.pack(),rtol=0,atol=1e-13)
        shifted = transport(s,2.,.6,.12,1.3)
        self.assertEqual(shifted.graph.edges,s.graph.edges)
        self.assertIs(shifted.cut,s.cut)
        self.assertIs(shifted.added,s.added)
        self.assertGreater(np.ptp(shifted.graph.nodes[:,2]),0)
        arcs = list(a.curves(shifted.graph))
        for (p,_),(r,_) in zip(arcs,arcs[1:]):
            np.testing.assert_allclose(p[-1]-p[-2],r[1]-r[0],atol=1e-12)
        for tip in ([3,15],[3,9]):
            s,_ = s.insert(q.c.line([6,12],tip),[1.,1.],(0,None))
        bent = transport(s,1.,0.,0.,1.)
        self.assertTrue(np.array_equal(bent.graph.nodes[[0,5,6]],s.graph.nodes[[0,5,6]]))
        self.assertFalse(np.array_equal(bent.graph.nodes[4],s.graph.nodes[4]))

    def test_edge_union_charged_once(self):
        items = list(product(*(range(i,20,4) for i in range(4))))
        selected = list(shortlist(items,q.PAIRS,245))
        edges = {tuple(sorted((v[i],v[j]))) for v in selected for i,j in q.PAIRS}
        self.assertGreaterEqual(len(selected),2)
        self.assertLessEqual(18*len(edges),245)
        for group in items:
            if group not in selected:
                extra = {tuple(sorted((group[i],group[j]))) for i,j in q.PAIRS}
                self.assertGreater(18*len(edges|extra),245)
        self.assertEqual(list(shortlist(items,q.PAIRS,107)),[])

    def test_label_free_ties(self):
        strengths = [(.1,),(-.7,),(.3,),(.5,)]
        options = list(product(*(range(i,20,4) for i in range(4))))
        def sequence(order):
            rank = [strengths[i] for i in order]
            v = [tuple((opt[p]//4)*4+i for i,p in enumerate(order)) for opt in options]
            ordered = sorted(v,key=lambda x:preference(x,rank))
            return [(strengths[order[k%4]],k//4) for k in extend_order(ordered,rank,15)]
        self.assertEqual(sequence([0,1,2,3]),sequence([2,0,3,1]))

    def test_support_and_exact_flags_before_margin(self):
        local = [dict(score=[0,0,0],key=i,margins=[.08]) for i in range(6)]
        def rows(i,j,width):
            peak = .74 if i==0 else np.nextafter(.74,1.) if i==4 else .53
            return np.full(1+6*width**2,peak)
        log = SimpleNamespace(local=local.__getitem__,table=SimpleNamespace(rows=rows),
                    items=[dict(physical=dict(radial=0.))]*6)
        def score(i):
            return rank(log,(i,1,2,3))
        self.assertLess(score(0),score(4))
        self.assertLess(score(5),score(0))
        local[5]["score"][-1] = 1
        self.assertGreater(score(5),score(4))
        local[5]["score"][-1] = 0
        local[5]["key"] = 2
        self.assertGreater(score(5),score(4))


if __name__=="__main__":
    unittest.main()
