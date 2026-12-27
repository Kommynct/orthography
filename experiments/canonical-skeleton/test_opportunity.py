import copy
from fractions import Fraction
import unittest

import opportunity_observations as obs
import opportunity_program as program
from response_audit import ROOT, read
import verify_opportunity as verify


class OpportunityTests(unittest.TestCase):
    def test_exposed_negative_and_slot_permutation(self):
        out = ROOT/"response-audit-20261227-10"
        for h,name in enumerate(("start","end")):
            controls = read(out/(name+".json"))
            expected = [[1,1] if h else [2,0],[3,0],[0,2],[0,1]]
            for i in (2,0,3,1):
                state = obs.t.f.restore(controls[i]["state"])
                record = obs.facts(state)
                self.assertEqual(record["uncertified"],[])
                self.assertEqual(record["key"][:2],expected[i])
            self.assertEqual(record["key"][2:],["1/3"]*3)
        for x,y in verify.audit.tables(out):
            self.assertEqual((x.reshape(6,-1)>.74).sum(1).tolist(),[0,6535,0,0,0,16])
            self.assertEqual((y.reshape(6,-1)>.74).sum(1).tolist(),[0,0,0,0,0,16])
            self.assertGreater(y[35090],.74)
        verify.directional(out,True)
        self.assertEqual((out/"state.json").read_bytes(),verify.prior.saved(read(out/"start.json")))
        decision = read(out/"summary.json")["decision"]
        self.assertTrue(decision["progress"])
        self.assertFalse(decision["replace"])

    def test_same_tape_different_edits_no_renderer(self):
        # Algebra only. No scores, export, selection or additional measured groups.
        seed = "3275a904"*5
        plan = program.design(seed,dict(operations=["divide","open"]))
        other = program.design(seed,dict(operations=["open","divide"]))
        self.assertEqual(plan["slots"][:2],other["slots"][1::-1])
        self.assertNotEqual(plan,program.design("f"*40,plan["spec"]))
        states = program.endpoint(plan)
        before = program.change(plan,states,0,1,reverse=True)
        for i,(s,t) in enumerate(zip(before,states,strict=True)):
            for side,obj in (("before",s),("after",t)):
                verify.prescribed(obj,plan["slots"][i][side])
                self.assertFalse(obs.facts(obj)["uncertified"])
        self.assertIs(obs.facts(before[0])["key"][2],False)
        self.assertIs(obs.facts(states[1])["key"][2],True)
        for i in (0,1):
            mid = program.change(plan,before,i)
            again = program.change(plan,mid,1-i)
            for s,t in zip(again,states,strict=True):
                self.assertEqual(s.graph.serial(),t.graph.serial())
            with self.assertRaises(ValueError):
                program.change(plan,mid,i)
        with self.assertRaises(ValueError):
            program.change(plan,before,2)
        bad = copy.deepcopy(plan["slots"][0]["after"])
        bad[1]["handles"][0][0] += 2**-30
        with self.assertRaises(AssertionError):
            verify.prescribed(states[0],bad)
        self.assertEqual(program.switches(plan,"10")[0][-1],[[12.,12.],True])
        self.assertEqual(program.switches(plan,"10")[1][-1],[[12.,12.],True])
        self.assertEqual(program.switches(plan,"01")[0][-1],[[12.,12.],False])
        self.assertEqual(program.switches(plan,"01")[1][-1],[[12.,12.],False])

    def test_lower_pole_rejection_and_curvature_equation(self):
        out = ROOT/"response-audit-20261227-11"
        guard = read(out/"end-guards.json")
        self.assertEqual(verify.inspect(guard),(True,False))
        self.assertEqual(len(guard["misses"]),22)
        for i,p,k,m in guard["misses"]:
            self.assertEqual([i,k],[0,0])
            row = guard["traces"][i][3*p+k]
            self.assertTrue(row["extraction"][m]["link"]["linked"])
            self.assertTrue(all(probe["values"][:4]==[True]*4 for name,probe in
                                row["probes"].items() if name in ("node_3","node_7")))
            self.assertIn(row["extraction"][m]["loss"][1],("node_3","node_7"))
        self.assertEqual((out/"state.json").read_bytes(),verify.prior.saved(read(out/"start.json")))
        for word in ("0","f"):
            spec = dict(operations=["divide"],revision=2)
            plan = program.design(word*40,spec)
            obj = program.endpoint(plan)[0]
            verify.prescribed(obj,plan["slots"][0]["after"],curvature=True)
            self.assertFalse(obs.facts(obj)["uncertified"])
            old = program.design(word*40,dict(spec,revision=1))
            original = program.endpoint(old)[0]
            self.assertEqual(original.graph.nodes.tolist(),obj.graph.nodes.tolist())
            with self.assertRaises(AssertionError):
                verify.prescribed(original,old["slots"][0]["after"],curvature=True)

    def test_hull_from_rays_and_retained_conflict(self):
        out = ROOT/"response-audit-20261227-12"
        for name in verify.audit.NAMES:
            self.assertEqual(verify.inspect(read(out/(name+"-guards.json"))),(True,True))
        for x,y in verify.audit.tables(out):
            self.assertEqual((y>.74).sum(),402)
            self.assertGreater(y[13567],.74)
            self.assertTrue((y.reshape(6,-1)[:,0]<=.74).all())
        self.assertEqual((out/"state.json").read_bytes(),verify.prior.saved(read(out/"start.json")))
        for word in ("0","f","b","2"):
            plan = program.design(word*40,dict(revision=3,operations=["open","divide"]))
            states = program.endpoint(plan)
            start = program.change(plan,states,0,1,reverse=True)
            for slot,state in enumerate(states):
                verify.prescribed(state,plan["slots"][slot]["after"],curvature=True)
                self.assertFalse(obs.facts(state)["uncertified"])
                self.assertGreaterEqual(obs.a.axis_quality(state.graph)["shortest_edge"],1.5)
            loop = states[0].graph
            self.assertEqual(obs.facts(states[0])["key"],[0,1,"contains segment"])
            self.assertNotEqual(obs.facts(states[0])["key"],obs.facts(start[1])["key"])
            chord = start[0].graph.nodes
            y = loop.nodes[:,1]
            for h,v in enumerate((min(y),max(y))):
                self.assertEqual(program.switches(plan,"11")[0][h],
                                 [loop.nodes[y==v,:2].mean(0).tolist(),True])
            self.assertEqual(program.switches(plan,"11")[0][2],
                             [chord[:,:2].mean(0).tolist(),False])
            self.assertEqual(chord.tolist(),
                             loop.nodes[[loop.nodes[:,0].argmin(),loop.nodes[:,0].argmax()]].tolist())

    def test_supported_replacement_includes_rare_ray_failures(self):
        out = ROOT/"response-audit-20261227-13"
        for name in verify.audit.NAMES:
            self.assertEqual(verify.inspect(read(out/(name+"-guards.json"))),(True,True))
        for x,y in verify.audit.tables(out):
            self.assertEqual((x.reshape(6,-1)>.74).sum(1).tolist(),[6535,6535,9,0,0,0])
            self.assertFalse((y>.74).any())
            self.assertLessEqual(abs(y.max()-y[639]),1e-12)
        verify.directional(out,True)
        self.assertTrue(read(out/"summary.json")["decision"]["replace"])
        self.assertEqual((out/"state.json").read_bytes(),verify.prior.saved(read(out/"end.json")))

    def test_contacts_fail_closed(self):
        def line(x,y):
            return [tuple(map(Fraction,p)) for p in obs.q.c.line(x,y)]
        path = line([0,0],[6,0])
        self.assertTrue(obs.separate(path,line([6,0],[6,3])))
        self.assertTrue(obs.separate(path,line([6,0],[9,0])))
        self.assertTrue(obs.separate(path,line([0,2**-45],[6,2**-45])))
        self.assertFalse(obs.separate(path,line([3,0],[3,3])))  # undeclared contact
        self.assertFalse(obs.separate(path,line([3,-3],[3,3])))
        self.assertFalse(obs.separate(path,line([3,0],[9,0])))
        self.assertFalse(obs.separate(path,path[::-1]))

    def test_old_vacancy_loss_still_blocks(self):
        out = ROOT/"response-audit-20261227-09"
        g = read(out/"end-guards.json")
        self.assertEqual(len(g["misses"]),62)
        state = obs.t.f.restore(read(out/"end.json")[0]["state"])
        sites = obs.facts(state)["sites"]
        for row in g["traces"][0]:
            probes = {k:[v["point"],v["expected"]] for k,v in row["probes"].items()}
            kept = verify.check_view(row,sites,probes,[1,2],0)
            row["values"] = list(map(tuple,row["values"]))
            self.assertEqual(list(kept),obs.diagnose(row,(1,2)))
        self.assertEqual(sum(e["loss"] is not None for row in g["traces"][0]
                             for e in row["extraction"]),62)


if __name__=="__main__":
    unittest.main()
