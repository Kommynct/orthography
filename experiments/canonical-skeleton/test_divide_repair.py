import unittest

import numpy as np

import divide_observations as obs
import divide_repair as run
from response_audit import ROOT, read
import verify_divide_repair as verify
import verify_stem_repair as stem


class DivideTests(unittest.TestCase):
    def test_prior_rival_loses_hole_before_thinning(self):
        out = ROOT/"response-audit-20261227-08"
        for name in ("start","end"):
            g = read(out/(name+"-guards.json"))
            self.assertEqual(stem.inspect(g),(False,False))
            self.assertEqual(g["misses"],[[2,p,0,m] for p in range(33) for m in range(2)])
            for row in g["traces"][2][::3]:
                self.assertEqual(row["values"],[[1,2]]+[[1,1]]*5)
                self.assertEqual(row["first_loss"],["filtered","topology"])
        for x,y in verify.audit.tables(out):
            self.assertEqual((x.reshape(6,-1)>.74).sum(1).tolist(),[0,0,6535,2175,0,0])
            self.assertEqual((y.reshape(6,-1)>.74).sum(1).tolist(),[0,2178,0,2175,0,0])
            self.assertTrue(x[7658]<=.74<y[7658])
        self.assertTrue(read(out/"restart.json")["edit"]["confirmed"])
        self.assertEqual((out/"state.json").read_bytes(),verify.audit.prior.saved(read(out/"start.json")))

    def test_both_routes_and_physical_cap_identity(self):
        cases = run.cases()
        for h,case in enumerate(cases.values()):
            verify.prescribed([{"s":s} for s in case],h)
            keys = [obs.facts(s,i)["key"] for i,s in enumerate(case)]
            self.assertEqual(keys,[[0,2] if h else [0,1,"line"],[3,"1/3","1/3","1/3"],
                                   [1,1,"33/34"],[0,1,"no line"]])
        a,b = [list(obs.a.curves(v[0].graph)) for v in cases.values()]
        for h,i in enumerate((1,2,6,7)):
            self.assertTrue(np.array_equal(a[h][0],b[i][0]))
            self.assertTrue(np.array_equal(a[h][1],b[i][1]))
        self.assertEqual(run.edge.payload(cases["end"]),run.edge.payload(run.divide(cases["start"])))
        with self.assertRaises(ValueError):
            run.divide(cases["end"])
        with self.assertRaises(ValueError):
            run.join(cases["start"])

    def test_bowed_rail_cannot_use_straight_span_proof(self):
        s = run.join(run.endpoint())[0]
        g = s.graph
        handles = g.handles.copy()
        handles[4,0,1] -= .125
        with self.assertRaisesRegex(ValueError,"two straight rails"):
            obs.facts(s.replace_graph(obs.a.Graph(g.nodes,g.edges,handles)),0)


if __name__=="__main__":
    unittest.main()
