import unittest

import numpy as np

import counter_observations as obs
import counter_repair as run
import verify_counter_repair as verify
import verify_enclosure_repair as previous
from response_audit import ROOT, read


class CounterTests(unittest.TestCase):
    def test_previous_eligibility_and_axis_exclusion(self):
        out = ROOT/"response-audit-20261227-04"
        for name in ("start","end"):
            g = read(out/(name+"-guards.json"))
            self.assertEqual(previous.inspect(g),(True,False))
            self.assertEqual(g["misses"],[[2,11,2,1],[2,17,1,1],[2,29,1,1]])
        for scores in verify.audit.tables(out):
            self.assertEqual((scores>.74).sum(1).tolist(),[6535,687])
            self.assertFalse((scores[:,19605:]>.74).any())
            self.assertTrue(scores[0,6535]<=.74<scores[1,6535])
            self.assertTrue(scores[0,11084]<=.74<scores[1,11084])
        self.assertTrue(read(out/"restart.json")["edit"]["confirmed"])
        self.assertEqual((out/"state.json").read_bytes(),verify.audit.prior.saved(read(out/"start.json")))

    def test_reversible_attachment_and_invariant(self):
        states = run.cases()
        for h,case in enumerate(states.values()):
            verify.prescribed([{"s":s} for s in case],h)
            facts = [obs.facts(s,i) for i,s in enumerate(case)]
            self.assertEqual(facts[0]["key"],[0,2] if h else [1,1,"3/4"])
            self.assertEqual(facts[1]["key"],[1,1,"33/32"])
            self.assertEqual(len(set(tuple(z["key"]) for z in facts)),4)
        same = run.edge.payload(run.detach(states["end"]))
        self.assertEqual(same,run.edge.payload(states["start"]))
        with self.assertRaises(ValueError):
            run.attach(states["end"])
        with self.assertRaises(ValueError):
            run.detach(states["start"])
        # A stretched single counter with the same stem fraction must be unresolved.
        a,b,*_ = states["start"]
        g = b.graph
        nodes = g.nodes.copy()
        nodes[4,0] = 16.875
        other = b.replace_graph(obs.a.Graph(nodes,g.edges,g.handles.copy()))
        self.assertEqual(obs.facts(a,0)["key"],obs.facts(other,1)["key"])

    def test_incidence_requires_both_closed_paths_and_the_bridge(self):
        m = np.zeros((17,25),bool)
        m[3:14,2] = m[3:14,8] = m[3:14,16] = m[3:14,22] = True
        m[3,2:9] = m[13,2:9] = m[3,16:23] = m[13,16:23] = True
        m[8,8:17] = True
        def frame(p):
            return np.asarray(p)[::-1]
        roots = np.array([[8,8],[16,8]])
        ends = np.array([[2,8],[22,8]])
        self.assertTrue(obs.linkage(m,frame,roots,ends))
        self.assertFalse(obs.linkage(m,frame,roots,ends[::-1]))
        self.assertFalse(obs.linkage(m,frame,roots+[2,0],ends))
        for cut in ((8,12),(3,4),(13,19)):
            z = m.copy()
            z[cut] = False
            self.assertFalse(obs.linkage(z,frame,roots,ends))
        m[:,16:] = False
        self.assertTrue(obs.linkage(m,frame,roots[:1],ends[:1]))
        self.assertFalse(obs.linkage(m,frame,roots,ends))


if __name__=="__main__":
    unittest.main()
