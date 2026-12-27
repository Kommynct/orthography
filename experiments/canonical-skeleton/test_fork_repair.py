"""Regressions for D7. No eligibility screening of the exposed case."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

import fork_observations as obs
import fork_repair as run
import verify_fork_repair as audit
from response_audit import ROOT, read


class ForkTests(unittest.TestCase):
    def test_response_workflow_limits_and_manifest(self):
        import re
        root = Path(__file__).resolve().parents[2]
        text = (root/".github/workflows/response-audit.yml").read_text()
        commands = re.findall(r"^        run: \|\n((?:          [^\n]*\n)+)",text,re.M)
        self.assertEqual(len(commands),text.count("        run:"))
        self.assertGreaterEqual(len(commands),4)
        for command in commands:
            self.assertLessEqual(sum(len(line)-10 for line in command.splitlines(True)),21000)
        files = (root/"ci/response-audit-inputs.txt").read_text().splitlines()
        pinned = set()
        for entry in files:
            digest,path = entry.split()
            self.assertRegex(digest,r"^[0-9a-f]{40}$")
            self.assertNotIn(path,pinned)
            self.assertTrue((root/path).is_file())
            pinned.add(path)
        self.assertGreaterEqual(len(pinned),137)
        self.assertGreaterEqual(sum(path.endswith("/SHA256SUMS") for path in pinned),20)
        self.assertTrue({"ci/hosted.lock","PROJECT_STATE.md",
                         "experiments/canonical-skeleton/verify_fork_repair.py"}<=pinned)

    def test_prior_evidence(self):
        d6 = ROOT/"response-audit-20261226-01"
        summary = read(d6/"summary.json")
        self.assertEqual(summary["request"],"9d3f32cd93aa79432301889f13d8021803e8e8ac")
        self.assertTrue(summary["verified"])
        self.assertEqual(summary["directional_maxima"],279198)
        self.assertEqual(summary["archive_error"],0)

    def test_order_and_restored_graph(self):
        cases = run.cases()
        self.assertEqual(tuple(cases),run.NAMES)
        for h,states in enumerate(cases.values()):
            audit.prescribed([{"s":s} for s in states],h)
            self.assertEqual(obs.facts(states[0],0)["key"][0],3+h)
            self.assertEqual(len({tuple(obs.facts(s,i)["key"]) for i,s in enumerate(states)}),4)
        with self.assertRaises(ValueError):
            run.bifurcate(cases["end"])
        with self.assertRaises(ValueError):
            run.reverse(cases["start"])

    def test_overlay_precision_is_part_of_each_restored_program(self):
        from dataclasses import replace
        self.assertEqual(run.q.GRID,1e-9)
        for h,states in enumerate(run.cases().values()):
            group = [{"s":s} for s in run.restore(run.payload(states))]
            audit.prescribed(group,h)
            for i,z in enumerate(group):
                for wrong in (0.,1e-10,np.nextafter(1e-9,1.)):
                    changed = group.copy()
                    changed[i] = {"s":replace(z["s"],precision=wrong)}
                    with self.assertRaisesRegex(AssertionError,"overlay precision"):
                        audit.prescribed(changed,h)

    def test_combined_affine_and_permutation(self):
        pts = np.array([[0,0],[-2,-3],[-2,3],[4,0]])
        alt = pts[[0,3,1,2]]@np.array([[-2,1],[1,3]])+[7,9]
        self.assertEqual(obs.dependence(pts),obs.dependence(alt))
        alt[1,0] -= 1
        self.assertNotEqual(obs.dependence(pts),obs.dependence(alt))
        with self.assertRaises(ValueError):
            obs.dependence(pts*0)

    def test_rollback_replacement_and_corrupt_stage(self):
        data = [run.payload(s) for s in run.cases().values()]
        with TemporaryDirectory() as name:
            for take in (False,True):
                dest = Path(name)/f"{take}.json"
                record = run.t.transaction(dest,*data,take)
                self.assertEqual(dest.read_bytes(),data[int(take)])
                self.assertEqual(record["result"],record["trial" if take else "original"])
            dest = Path(name)/"corrupt.json"
            with self.assertRaises(ValueError):
                run.t.transaction(dest,data[0],b"[]",True)
            self.assertEqual(dest.read_bytes(),data[0])
            self.assertFalse(dest.with_suffix(".stage").exists())

    def test_primary_and_independent_both_directions(self):
        # Repeated masks exercise exact cache reuse, asymmetric transforms
        # and exact ties. The numerical control is independent of D7.
        group = []
        for i,state in enumerate(run.q.joint_empty()):
            state,_ = state.insert(run.q.c.line([8,9],[14,9+i]),[1.,1.])
            mask = np.eye(8,dtype=bool)
            mask[2,2:3+i] = True
            points = {ch:np.argwhere(mask)[:,::-1].astype(float) for ch in run.a.CHANNELS}
            points["axis"] = run.a.axis_points(state.graph)
            group.append(dict(s=state,phases=[dict(points=points,stages=[(mask,mask)]*3)]))
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            dest = out/"tiny.npz"
            opts = dict(within=True,directions=True)
            run.j.measure([group,group],[(0.,0.)],dest,**opts)
            def verify():
                return run.d.verify([group,group],out,expected_groups=2,phase_count=1,
                                    filename=dest.name,within=True)
            proof = verify()
            self.assertLessEqual(proof["selected_error"],1e-12)
            with np.load(dest,allow_pickle=False) as raw:
                data = dict(raw)
            self.assertEqual(data["tie_counts"].shape,(12,7,2,2))
            self.assertGreater(data["tie_counts"][...,1].max(),1)
            # Alter only the losing direction. A reduced maximum cannot detect this.
            choice = int(not data["reverse"][0,1])
            data["directed"][0,1,choice] -= .01
            np.savez_compressed(dest,**data)
            with self.assertRaises(ValueError):
                verify()

    def test_protection_requires_both_ends(self):
        z = np.full((2,39210),.55)
        ok = dict(valid=True,retained=True,uncovered=[])
        def move(start=ok,end=ok,verified=True):
            return run.transition(z,z.copy(),start,end,verified)
        self.assertFalse(move()["replace"])
        z[0,1] = .9
        self.assertTrue(move()["replace"])
        self.assertFalse(move(verified=False)["progress"])
        self.assertFalse(move(start=dict(ok,retained=False))["progress"])
        self.assertFalse(move(end=dict(ok,retained=False))["feasible"])
        z[1,2] = np.nextafter(.74,1.)
        self.assertEqual(move()["new"],[2])
        self.assertFalse(move()["progress"])
        z[1,2] = .74
        z[0,:19605] = .91
        self.assertFalse(move()["progress"])

    def test_fixed_failure_and_drift(self):
        z = np.full((2,39210),.5)
        z[0,0] = .97
        z[:,19605] = .78
        state = dict(valid=True,retained=True,uncovered=[[1,2]])
        row = run.transition(z,z.copy(),state,state,True)
        self.assertTrue(row["progress"])
        self.assertFalse(row["covered"] or row["replace"])
        z[1,19605] += 2e-12
        with self.assertRaises(ValueError):
            run.transition(z,z.copy(),state,state,True)


if __name__=="__main__":
    unittest.main()
