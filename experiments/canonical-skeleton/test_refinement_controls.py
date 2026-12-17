import json
import unittest

import numpy as np

import refinement_controls as r


class RefinementTests(unittest.TestCase):
    def test_wire_roundtrip_and_micro_edits(self):
        for hard in (False,True):
            base = r.panel(hard)
            roots = [r.q.serial(s) for s in base]
            for kind in ("split","micro","broad"):
                rows = json.loads(r.wire(r.packet(base,hard,kind)))
                for i,(chosen,proof) in enumerate(r.decide(roots,rows)):
                    self.assertEqual(proof["unchanged"],kind=="split")
                    self.assertEqual(r.wire(chosen),r.wire(roots[i] if kind=="split" else rows[i]["presented"]))
                    self.assertLessEqual(proof["restriction_error"],1e-10)
                    self.assertLessEqual(proof["length_error"],1e-8)

    def test_bad_transcript(self):
        base = r.panel(False)
        parent = r.q.serial(base[0])
        row = r.packet(base,False,"split")[0]
        for steps in ([],[[0,0.]],[[0,1.]],[[0,float("nan")]],[[True,.5]],[[5,.5]]):
            with self.assertRaises(ValueError):
                r.resolve(parent,dict(row,steps=steps))
        with self.assertRaises(ValueError):
            r.resolve(r.q.serial(base[1]),row)
        with self.assertRaises(ValueError):
            r.resolve(parent,dict(row,parent="0"*64))
        _,proof = r.resolve(parent,dict(row,steps=[[0,.25]]))
        self.assertFalse(proof["unchanged"])

    def test_real_attachments_and_metadata(self):
        base = r.panel(False)
        parent = r.q.serial(base[1])
        row = r.packet(base,False,"split")[1]
        s = r.restore(row["presented"])
        g = s.graph
        p = r.a.c.line(g.nodes[-1,:2],[16.,12.])
        attached,_ = s.insert(p,[1.12]*2,(len(g.nodes)-1,None))
        reverse = s.replace_graph(r.a.Graph(g.nodes,tuple((v,u) for u,v in g.edges),g.handles[:,::-1].copy()))
        finer = r.q.f.State(g,s.added,s.cut,1e-10)
        for candidate in (attached,reverse,finer):
            presented = r.q.serial(candidate)
            data,info = r.resolve(parent,dict(row,presented=presented))
            self.assertFalse(info["unchanged"])
            self.assertEqual(r.wire(data),r.wire(presented))

    def test_independent_restriction(self):
        base = r.panel(True)[0]
        copy,_ = r.replay(base,r.recipe(base,True))
        self.assertEqual(copy.graph.edges,((0,2),(2,3),(3,1)))
        for s in r.panel(False):
            self.assertEqual(r.v.curves.topology(s.region(.01))[0],1)

    def test_turnover_attribution(self):
        x = np.zeros(2922)
        x[:4] = [.95,.8,.74,.5]
        y,z = x.copy(),x.copy()
        y[:4] = [.7,.84,.8,.5]
        z[:4] = [.68,.72,.79,.9]
        result = r.effects(x,y,z)
        self.assertEqual((result["prior_repairs"],result["prior_damage"]),(1,1))
        self.assertEqual(result["against_source"]["repaired"],2)
        self.assertEqual(result["against_split"]["new"],1)
        self.assertFalse(result["against_source"]["protected_score_gain"])
        self.assertTrue(r.effects(x,y,y)["identical_to_split"])
