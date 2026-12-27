"""Invariants and filter controls without construction outcomes or challenge starts."""
import unittest
import inspect

import numpy as np

from collective_activation import parameters
from collective_starts import starts,PERM
from collective_worker import run
from development_table import Table
from verify_collective_audit import equal


class CollectiveTests(unittest.TestCase):
    def test_factorial_and_order(self):
        x = starts(bytes(range(64)))
        self.assertEqual(x["A"]["basis"],x["C"]["basis"])
        self.assertEqual(x["B"]["initial"],x["C"]["initial"])
        self.assertEqual(x["H"],dict(x["A"],method="linear"))
        self.assertEqual(x["P"],dict(x["A"],order=PERM))
        self.assertRaises(ValueError,starts,bytes(64))
        theta = parameters(bytes(16),bytes(range(16)))
        self.assertEqual(theta.shape,(4,4))
        np.testing.assert_allclose(theta[:,:3].sum(axis=0),0.,atol=1e-12)
        self.assertRaises(ValueError,Table(0).compare,(2,0,0),(3,0,0))

    def test_numerical_parity_and_strict_flags(self):
        threshold = np.array([.74],np.float64)
        self.assertLess(equal(threshold,threshold-1e-13),1e-12)
        for invalid in (threshold+1e-13,threshold-1e-8,threshold.astype(np.float32),np.array([np.nan])):
            self.assertRaises(AssertionError,equal,threshold,invalid)

    def test_historical_source(self):
        import joint_response_controls as original
        import collective_activation as current
        self.assertEqual(original.PROBES,current.PROBES)
        for name in ("contrast","chart"):
            self.assertEqual(inspect.getsource(getattr(original,name)),inspect.getsource(getattr(current,name)))

    def test_edge_bound_and_choice_conflict(self):
        from verify_collective_transaction import coupling
        a,b = [.8,.6]+[.5]*4,[.6,.8]+[.5]*4
        opts = [dict(local=[0,0,0,0],peak=max(x)) for x in (a,b)]
        r = coupling(opts,[a,b])
        self.assertTrue(r["all"]["conflict_only"])
        opts[0]["local"][0] = 1
        r = coupling(opts,[a,b])
        self.assertEqual(r["screened"]["impossible_edges"].tolist(),[1])
        opts[1]["local"][1] = 1
        self.assertIsNone(coupling(opts,[a,b])["screened"])

    def test_mapping_and_changes(self):
        from verify_collective_transaction import align,turnover
        v = np.arange(6*6535*2).reshape(6,6535,2)
        w = align(v,PERM)
        self.assertTrue(np.array_equal(align(w,list(np.argsort(PERM))),v))
        self.assertTrue(np.array_equal(w[0],v[4]))
        self.assertTrue(np.array_equal(w[1,0],v[0,0,::-1]))
        self.assertEqual(w[1,1+33*7+2,0],v[0,1+33*2+7,1])
        x = turnover((v,v),(v,v))
        self.assertTrue(all(len(items)==0 for items in x.values()))

    def test_export_empty(self):
        from feasibility_observations import t,q
        blob = t.wire([dict(state=q.serial(s),path="") for s in q.joint_empty()])
        t.reload_bytes(blob)

    def test_deformation_incidence_and_layers(self):
        import elastic_edit as move
        from shapely.geometry import box
        from intervention_trace import incidence
        q = move.q
        s,_ = q.joint_empty()[0].insert(q.c.line([6.,12.],[18.,12.]),[1.1,1.1])
        s = s.surgery(add=box(11,11,13,13),cut=box(9,11,10,12))
        loop = move.open_path(s,.2,1.)
        fork = move.spread(s,.3)
        for v,cycles,tips in ((move.bend(s,.3),0,2),(fork,0,3),
                 (loop,1,0),(move.open_path(s,-.1,.72),1,1),(move.cleave(loop,.2),2,0)):
            x = incidence(v.graph)
            self.assertEqual((x["components"],x["cycles"],x["terminals"]),(1,cycles,tips))
            self.assertTrue(np.isfinite(v.graph.pack()).all())
            self.assertEqual(v.precision,s.precision)
            self.assertIs(v.added,s.added)
            self.assertIs(v.cut,s.cut)

    def test_isolated_stack(self):
        reply,images,cost = run({"method":"smoke"})
        self.assertEqual(reply["journal"]["table"]["units"],7)
        self.assertEqual(images["ink"].shape,(2,112,112))
        self.assertEqual(images["masks_14"].shape,(2,2,64,64))
        self.assertFalse(any("results/" in p or p.endswith("opportunity_spec.json") for p in reply["imports"]))
        self.assertEqual(len(reply["empty"]),4)
        self.assertLessEqual(cost["seconds"],45.)


if __name__=="__main__":
    unittest.main()
