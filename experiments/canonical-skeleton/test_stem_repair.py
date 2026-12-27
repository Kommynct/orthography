import unittest

import numpy as np

from response_audit import ROOT, read
import stem_observations as obs
import stem_repair as run
import verify_stem_repair as verify


class StemTests(unittest.TestCase):
    def test_redraw_has_no_binding_replacement(self):
        out = ROOT/"response-audit-20261227-07"
        old = ROOT/"response-audit-20261227-06"
        decision = read(out/"paired.json")
        self.assertFalse(decision["binding_repair"] or decision["original"]["replace"])
        self.assertTrue(decision["exact"]["replace"])
        self.assertEqual((out/"binding-state.json").read_bytes(),(old/"state.json").read_bytes())
        traces = read(out/"rounding.json")
        self.assertEqual([z["changed_pixels"] for z in traces],[0]*8+[3,3])
        for z in traces[-2:]:
            self.assertEqual(z["legacy"]["minimized"],[1,0,0,5,3])
            self.assertEqual(z["exact"],[1,0,0,2,0])
            self.assertEqual([(k,j,u,v) for k,j,_,_,u,v in z["details"][0]["changed"]],
                             [(5,0,31,32),(9,0,31,32),(31,0,31,32)])
        for x,y in zip(verify.audit.tables(old),verify.audit.tables(out),strict=True):
            self.assertTrue(np.array_equal(x>.74,y>.74))
            self.assertEqual((abs(x-y)>1e-12).sum(axis=1).tolist(),[198,0])

    def test_inverse_and_fixed_rivals(self):
        cases = run.cases()
        for h,case in enumerate(cases.values()):
            verify.prescribed([{"s":s} for s in case],h)
            keys = [obs.facts(s,i)["key"] for i,s in enumerate(case)]
            self.assertEqual(keys,[[h,1,"asymmetric"],[3,"1/3","1/3","1/3"],
                                   [0,2],[0,1,"symmetric"]])
        self.assertEqual(run.edge.payload(cases["start"]),run.edge.payload(run.retract(cases["end"])))
        with self.assertRaises(ValueError):
            run.project(cases["end"])
        with self.assertRaises(ValueError):
            run.retract(cases["start"])

    def test_unsupported_symmetry_and_nonmonotone(self):
        ring = run.endpoint()[3]
        g = ring.graph
        self.assertEqual(obs.facts(ring,0)["key"],obs.facts(ring,3)["key"])
        for displacement,message in ((.125,"symmetry unresolved"),(3.,"monotone quadrant")):
            handles = g.handles.copy()
            handles[0,0,1] += displacement
            with self.assertRaisesRegex(ValueError,message):
                obs.symmetry(obs.a.Graph(g.nodes,g.edges,handles))


if __name__=="__main__":
    unittest.main()
