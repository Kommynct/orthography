import copy
import unittest

import numpy as np

import mixed_access as mixed
from opportunity_program import design
from response_audit import ROOT, read
import verify_mixed_access as verify


class SignedTests(unittest.TestCase):
    def test_reuse_rejects_changed_ink_before_extension(self):
        def item(ink):
            return {"record":dict(state={},path=ink)}
        base = [item(v) for v in "abcd"]
        for slot in (1,2,3):
            trial = base.copy()
            trial[slot] = item("x")
            with self.assertRaisesRegex(ValueError,"changed fixed"):
                mixed.edge.reuse_offsets(trial,base)

    def test_archive_edge_uses_same_verifier(self):
        out = ROOT/"response-audit-20261227-13"
        audit = verify.v.audit
        rows = audit.index(out)
        x,y = audit.tables(out)
        guard = [verify.v.inspect(read(out/(n+"-guards.json"))) for n in audit.NAMES]
        files = [verify.v.prior.saved(read(out/(n+".json"))) for n in audit.NAMES]
        move = read(out/"control.json")["move"]
        status = audit.transition(out,rows,x,y,list(map(all,guard)),[False,True],files,move,True,"")
        self.assertTrue(status["replace"])
        with self.assertRaises(AssertionError):
            audit.transition(out,rows,x,y,[True,True],[False,True],files,move,False,"")

    def test_signs_and_chart_identity_without_scoring(self):
        spec = dict(operations=["open"],revision=3,arms=list(mixed.NAMES),radius_step=2.**-28)
        self.assertEqual(spec["arms"],verify.NAMES)
        plan = design("12abcd34"*5,spec)
        end = mixed.p.endpoint(plan)
        start = mixed.p.change(plan,end,0,reverse=True)
        base = mixed.signed(start[0])
        signed = mixed.p.change(plan,(base,*start[1:]),0)
        self.assertEqual(mixed.q.serial(mixed.clear(signed[0])),mixed.q.serial(end[0]))
        s = mixed.radius(base,spec["radius_step"])
        self.assertEqual(mixed.q.serial(mixed.radius(s,-spec["radius_step"])),mixed.q.serial(base))
        self.assertTrue(np.array_equal(mixed.a.axis_points(base.graph),mixed.a.axis_points(s.graph)))
        for name,obj in [("base",base),("graph",signed[0]),("boundary",start[0]),("joint",end[0]),
                         ("plus",s),("split",base.split(0,.5)[0])]:
            group = [dict(s=z) for z in (obj,*end[1:])]
            verify.prescribed(plan,group,verify.NAMES.index(name))
        altered = copy.deepcopy(group)
        altered[0]["s"] = mixed.clear(base)
        with self.assertRaises(AssertionError):
            verify.prescribed(plan,altered,0)


if __name__=="__main__":
    unittest.main()
