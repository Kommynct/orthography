import unittest

import numpy as np

import chord_observations as obs
import chord_repair as run
from response_audit import ROOT, read
import verify_chord_repair as verify
import verify_divide_repair as split


class ChordTests(unittest.TestCase):
    def test_prior_clear_incidence_does_not_prove_vacancy(self):
        out = ROOT/"response-audit-20261227-09"
        g = read(out/"end-guards.json")
        self.assertEqual(split.inspect(g),(True,False))
        self.assertEqual(len(g["misses"]),62)
        rows = g["traces"][0]
        self.assertTrue(all(e["link"]["linked"] and e["topology"]==[1,2]
                            for row in rows for e in row["extraction"]))
        self.assertEqual([sum(bool(z["first_loss"] and z["first_loss"][0]==s) for z in rows)
                          for s in ("filtered","normalized")],[27,4])
        for x,y in verify.audit.tables(out):
            self.assertEqual((x.reshape(6,-1)>.74).sum(1).tolist(),[0,0,6535,4,0,0])
            self.assertEqual((y.reshape(6,-1)>.74).sum(1).tolist(),[0,0,0,4,0,0])
            self.assertTrue(y[21265]>.74)
        self.assertEqual((out/"state.json").read_bytes(),verify.audit.prior.saved(read(out/"start.json")))

    def test_stem_geometry_and_reversal(self):
        cases = run.cases()
        for h,case in enumerate(cases.values()):
            verify.prescribed([{"s":s} for s in case],h)
            keys = [obs.facts(s,i)["key"] for i,s in enumerate(case)]
            self.assertEqual(keys,[[1,1,"asymmetric"] if h else [2,0],[3,"1/3","1/3","1/3"],
                                   [0,2],[0,1,"symmetric"]])
        a,b = [list(obs.a.curves(v[0].graph)) for v in cases.values()]
        self.assertTrue(all(np.array_equal(p,q) for p,q in zip(a[1],b[4],strict=True)))
        self.assertEqual(run.edge.payload(cases["start"]),run.edge.payload(run.close(cases["end"])))
        with self.assertRaises(ValueError):
            run.expand(cases["end"])
        with self.assertRaises(ValueError):
            run.close(cases["start"])

    def test_overlapping_line_cannot_qualify(self):
        s = run.close(run.endpoint())[0]
        g = s.graph
        nodes = g.nodes.copy()
        nodes[1,0] = 15
        with self.assertRaisesRegex(ValueError,"through interval"):
            obs.facts(s.replace_graph(obs.a.Graph(nodes,g.edges,g.handles)),0)


if __name__=="__main__":
    unittest.main()
