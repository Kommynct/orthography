"""Archive regressions and counterexamples for the D5 measurement and decision paths."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

import branch_feasibility as run
import branch_observations as obs
import verify_branch_feasibility as verify
from response_audit import ROOT, read, save

D4 = ROOT/"response-audit-20261220-05"


class PriorEvidence(unittest.TestCase):
    def test_d4_finite_obstruction_and_spill(self):
        rows = verify.audit.index(D4)
        x,y = verify.audit.tables(D4)
        for scores in (x,y):
            flags = scores>.74
            stuck = np.flatnonzero(flags.all(0))
            self.assertEqual(len(stuck),498)
            self.assertTrue(all(rows[r][:2]==[0,1] and rows[r][2].endswith("/minimized") for r in stuck))
            self.assertEqual(sum(flags[3,:6535]),len(stuck))
            new = np.flatnonzero(flags[3]&~flags[0])
            self.assertEqual(len(new),182)
            self.assertTrue(all(rows[r][:2]==[1,2] for r in new))
            self.assertEqual(sum(rows[r][2]=="18/raw" for r in new),79)
        g = read(D4/"11-guards.json")
        self.assertTrue(np.asarray(g["kept"])[1:].all())
        misses = set((p,k) for _,p,k,_ in g["misses"])
        self.assertEqual((len(g["misses"]),len(misses)),(41,23))
        self.assertEqual(sum((rows[r][3],0) in misses
                             for r in stuck if rows[r][2]=="14/minimized"),291)
        self.assertEqual(sum((rows[r][3],[14,18,24].index(int(rows[r][2][:2]))) not in misses
                             for r in stuck),207)

    def test_d4_support_attribution_against_real_traces(self):
        for arm,slot,apex,incidence in (("00",1,2,4),("11",0,18,5)):
            g = read(D4/(arm+"-guards.json"))
            self.assertTrue(verify.audit.inspect_guard(g)[0])
            seq = g["traces"][slot]
            self.assertTrue(all(row["apex"][:5]==[True]*5 and row["extraction"][0]["incidence"]
                                and row["extraction"][0]["depth"]>0 for row in seq))
            self.assertEqual(sum(not row["apex"][-1] for row in seq),apex)
            self.assertEqual(sum(not row["extraction"][1]["incidence"] for row in seq),incidence)
            self.assertFalse(any(not row["apex"][-1] and not row["extraction"][1]["incidence"] for row in seq))


class BranchControls(unittest.TestCase):
    def test_programs_and_reloaded_paths(self):
        groups = run.factorial()
        self.assertEqual(tuple(groups),run.NAMES)
        for name,states in groups.items():
            axes = [obs.facts(s,i) for i,s in enumerate(states)]
            self.assertEqual(axes[0]["key"][0],2+int(name[0]))
            self.assertEqual(axes[1]["parallel"],name[1]=="1")
            self.assertEqual(len({tuple(z["key"]) for z in axes}),4)
            records = [dict(state=run.q.serial(s),path=run.q.v.path(s.region(run.q.v.FINE_TOL)))
                       for s in states]
            data = verify.audit.saved(records)
            self.assertEqual(data,run.t.wire(records))
            run.t.reload_bytes(data)
        start,end = groups["00"][0],groups["11"][0]
        self.assertTrue(np.array_equal(start.graph.nodes,end.graph.nodes[:3]))
        self.assertTrue(np.array_equal(start.graph.handles,end.graph.handles[:2]))
        self.assertTrue(start.region().difference(end.region()).area<1e-9)
        self.assertGreater(end.region().area,start.region().area)

    def test_invalid_or_repeated_edits(self):
        groups = run.factorial()
        for name,slots in (("00",()),("00",(2,)),("00",(1,1)),("10",(0,)),("01",(1,))):
            with self.assertRaises(ValueError):
                run.edit(groups[name],*slots)

    def test_local_losses_stay_separate_and_binding(self):
        row = dict(values=[(1,0)]*6,probes={"apex":dict(values=[True]*5+[False],expected=True)},
                   extraction=[dict(incidence=True,topology=(1,0),depth=1.) for _ in range(2)])
        self.assertEqual(obs.diagnose(row,(1,0)),[True,False])
        self.assertEqual(row["first_loss"],["minimized","apex"])
        row["probes"]["apex"]["values"] = [True]*6
        row["extraction"][0]["depth"] = None
        self.assertEqual(obs.diagnose(row,(1,0)),[False,True])
        row["values"][2] = (1,1)
        self.assertEqual(obs.diagnose(row,(1,0)),[False,False])
        self.assertEqual(row["first_loss"],["normalized","topology"])

    def test_link_and_terminal_conditions_are_binding(self):
        e = dict(incidence=True,topology=(1,0),link=dict(linked=False))
        row = dict(values=[(1,0)]*6,probes={},extraction=[e,dict(incidence=True,topology=(1,0),straddle=False)])
        self.assertEqual(obs.diagnose(row,(1,0)),[False,False])
        self.assertEqual(row["losses"],[["raw","link"],["minimized","straddle"]])

    def test_negative_probe_and_forged_evidence(self):
        g = {"axes":[{"incidence":{"terminals":2}}]}
        probes = dict(vertex=dict(values=[True]*6,expected=True,point=[12.,11.75]),
                      arm=dict(values=[False]*4+[True,False],expected=False,point=[12.,8.]))
        row = dict(values=[(1,0)]*6,probes=probes,extraction=[
            dict(topology=(1,0),terminal_pixels=2,junction_pixels=[],isolated=0,incidence=True,depth=2.)
            for _ in range(2)])
        self.assertEqual(obs.diagnose(row,(1,0)),[False,True])
        row = json.loads(json.dumps(row))
        self.assertEqual(verify.view(g,0,row),(False,True))
        for key,value in (("loss",None),("terminal_pixels",3)):
            forged = deepcopy(row)
            forged["extraction"][0][key] = value
            with self.assertRaises(AssertionError):
                verify.view(g,0,forged)

    def test_archived_row_join_and_fixed_rival_guard(self):
        with TemporaryDirectory() as path:
            out = Path(path)
            control = read(D4/"control.json")
            save(out/"control.json",control)
            for n in run.NAMES:
                save(out/(n+"-guards.json"),dict(kept=read(D4/(n+"-guards.json"))["kept"]))
            with np.load(D4/"full.npz",allow_pickle=False) as data:
                np.savez(out/"full.npz",values=data["values"])
            run.breakdown(out)
            extra = read(out/"breakdown.json")
            self.assertEqual(len(extra["always_failed"]),498)
            self.assertEqual(extra["supported_single_steps"],[])
            self.assertEqual(extra["by_pair"]["11"][0]["with_both_supported"],[[0,198],[0,6],[0,3]])
            self.assertEqual(extra["by_pair"]["11"][3]["failed"],[[0,21],[79,55],[0,27]])
            control["moves"]["00-01"]["replace"] = True
            save(out/"control.json",control)
            with self.assertRaisesRegex(ValueError,"fixed conflict"):
                run.breakdown(out)
