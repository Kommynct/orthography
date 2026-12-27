import unittest

import numpy as np

import hinge_observations as obs
import hinge_repair as run
import verify_hinge_repair as verify
from response_audit import ROOT, read


class HingeTests(unittest.TestCase):
    def test_prior_line_is_the_only_single_cover(self):
        out = ROOT/"response-audit-20261227-05"
        for i,name in enumerate(("start","end")):
            g = read(out/(name+"-guards.json"))
            self.assertEqual(verify.cycles.inspect(g),(True,bool(i)))
            self.assertEqual(len(g["misses"]),0 if i else 20)
        for scores in verify.audit.tables(out):
            self.assertEqual((scores>.74).sum(1).tolist(),[14492,13070])
            self.assertEqual((scores[1].reshape(6,-1)>.74).sum(1).tolist(),[0,6535,0,6535,0,0])
            self.assertTrue(scores[0,6891]<=.74<scores[1,6891])
        self.assertFalse(read(out/"restart.json")["edit"]["confirmed"])
        self.assertEqual((out/"state.json").read_bytes(),verify.audit.prior.saved(read(out/"start.json")))

    def test_hinge_roundtrip_and_rivals(self):
        cases = run.cases()
        for h,case in enumerate(cases.values()):
            verify.prescribed([{"s":s} for s in case],h)
            facts = [obs.facts(s,i) for i,s in enumerate(case)]
            self.assertEqual([z["key"] for z in facts],[[2+h,0],[1,1,"29/36"],[0,2],[0,1]])
        self.assertEqual(run.edge.payload(run.flatten(cases["end"])),run.edge.payload(cases["start"]))
        with self.assertRaises(ValueError):
            run.spread(cases["end"])
        with self.assertRaises(ValueError):
            run.flatten(cases["start"])
        s = cases["end"][0]
        g = s.graph
        nodes = g.nodes.copy()
        nodes[2,1] += .125
        with self.assertRaises(ValueError):
            obs.facts(s.replace_graph(obs.a.Graph(nodes,g.edges,g.handles)),0)

    def test_single_repeated_arm_cannot_substitute_for_two(self):
        mask = np.zeros((25,25),bool)
        for h in range(7):
            mask[12+h,12-h] = mask[12+h,12+h] = mask[12-h,12] = True
        def frame(p):
            return np.asarray(p)[::-1]
        check = obs.t.c3.terminal_view
        unit = np.array([[-1.,1.],[1.,1.],[0.,-1.]])
        unit /= np.linalg.norm(unit,axis=1)[:,None]
        self.assertTrue(check(mask,frame,np.array([12,12]),unit)["linked"])
        self.assertFalse(check(mask,frame,np.array([12,12]),unit[[0,0,2]])["linked"])
        self.assertFalse(check(mask,frame,np.array([12,14]),unit)["linked"])


if __name__=="__main__":
    unittest.main()
