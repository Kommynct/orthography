import unittest

import numpy as np

import enclosure_repair as run
import enclosure_observations as obs
import verify_enclosure_repair as verify
from response_audit import ROOT, read


class EnclosureTests(unittest.TestCase):
    def test_rivals_still_block_d7(self):
        out = ROOT/"response-audit-20261227-03"
        x,y = verify.audit.tables(out)
        for z in (x,y):
            self.assertEqual((z>.74).sum(1).tolist(),[6699,1694])
            self.assertEqual(int((z[0,19605:]>.74).sum()),164)
            self.assertEqual(int(((z[0]<=.74)&(z[1]>.74)).sum()),1000)
            self.assertTrue(z[0,7294]<=.74<z[1,7294])
        self.assertFalse(read(out/"verification.json")["decision"]["progress"])
        self.assertEqual((out/"state.json").read_bytes(),verify.audit.prior.saved(read(out/"start.json")))

    def test_single_edge_preserves_spans_and_reload(self):
        states = run.cases()
        for h,case in enumerate(states.values()):
            verify.prescribed([{"s":s} for s in case],h)
            facts = [obs.facts(s,i) for i,s in enumerate(case)]
            self.assertEqual([x["incidence"]["cycles"] for x in facts],[h,0,0,1])
            self.assertEqual(len({tuple(v["key"]) for v in facts}),4)
        original = run.edge.payload(states["start"])
        self.assertEqual(run.edge.payload(run.reopen(states["end"])),original)
        with self.assertRaises(ValueError):
            run.close(states["end"])
        with self.assertRaises(ValueError):
            run.reopen(states["start"])

    def test_cycle_must_be_attached_to_the_only_projecting_tip(self):
        mask = np.zeros((19,19),bool)
        mask[3:14,3] = mask[3:14,12] = True
        mask[3,3:13] = mask[13,3:13] = True
        mask[8,12:18] = True
        def frame(p):
            return np.array(p)[::-1]
        site = np.array([12,8])
        self.assertTrue(obs.rooted(mask,frame,site))
        self.assertFalse(obs.rooted(mask,frame,site+[2,0]))
        extra = mask.copy()
        extra[8,1:4] = True
        self.assertFalse(obs.rooted(extra,frame,site))
        open_path = mask.copy()
        open_path[8,3] = False
        self.assertFalse(obs.rooted(open_path,frame,site))
        mask[8,13] = False
        self.assertFalse(obs.rooted(mask,frame,site))

    def test_old_topology_assumption_rejects_distinct_declaration(self):
        g = read(ROOT/"response-audit-20261227-03"/"end-guards.json")
        self.assertEqual(verify.audit.inspect(g),(True,True))
        with self.assertRaises(AssertionError):
            verify.audit.prior.inspect_guard(g,view_check=verify.audit.view,holes=(1,0,0,1))


if __name__=="__main__":
    unittest.main()
