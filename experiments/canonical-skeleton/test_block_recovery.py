"""Engineering regressions. No scored problem, challenge, fit or candidate selection."""
import ast
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from blind_worker import invoke
from block_screen import source_text
from feasibility_observations import a, q, t
from joint_feasibility import extend_unique
import opportunity_program as programs
from recovery_input import read_start
from recovery_screen import assemble
from recovery_task import ROOT, design
from response_audit import PAIRS, save
import verify_opportunity as audit


class BlockTests(unittest.TestCase):
    def test_independent_hidden_effects(self):
        spec = dict(revision=3,operations=["open","divide"])
        previous = None
        for h in (0,255):
            seed = bytearray(range(100))
            seed[22:26] = bytes([h])*4
            seed[60:92] = bytes([h])*32
            plan = design(spec,bytes(seed))
            initial = [programs.draw(s,z["before"]) for s,z in zip(q.joint_empty(),plan["slots"],strict=True)]
            for member,item in zip(initial,plan["slots"],strict=True):
                audit.prescribed(member,item["before"],True)
            records = [dict(state=q.serial(s),withheld=h) for s in initial]
            # Only placeholder masks and scores cross the projection in this test.
            masks = np.zeros((4,33,2,64,64),bool)
            masks[:,:,:,1,1:4] = True
            scores = np.full((24,6535),float(h))
            scores[::4] = .5
            scores[4,3] = .9
            with TemporaryDirectory() as tmp:
                folder = Path(tmp)
                save(folder/"00.json",records)
                np.savez(folder/"00-audit-pixels.npz",**{"masks_"+str(s):masks for s in (14,18,24)})
                np.savez(folder/"full.npz",keys=[[i,k,j,j] for i,k in PAIRS for j in range(4)],values=scores)
                data = read_start(folder,plan["order"],name="00",width=4,areas=True)
            self.assertEqual(sum(x["failures"] for x in data["pairs"]),1)
            after = [specimen["after"] for specimen in plan["slots"][:2]]
            if previous:
                self.assertEqual(t.f.wire(data),previous[0])
                for x,y in zip(after,previous[1],strict=True):
                    self.assertNotEqual(x,y)
            previous = t.f.wire(data),after

    def test_reuse_requires_slot_program_path_and_pixels(self):
        def item(bit=0,precision=1e-9,path="one"):
            record = dict(identity=0,state=dict(precision=precision),path=path)
            stages = np.zeros((3,2,1,1),bool)
            return dict(record=record,phases=[dict(ink=np.array([bit]),stages=stages)]*5)
        def extend(group):
            for z in group:
                z["phases"].extend([z["phases"][0]]*28)
        seen = {}
        with patch("joint_feasibility.extend",extend):
            self.assertEqual(extend_unique([item()],seen),0)
            self.assertEqual(extend_unique([item()],seen),28)
            self.assertEqual(extend_unique([item(precision=1e-8)],seen),0)
            self.assertEqual(extend_unique([item(path="two")],seen),0)
            with self.assertRaisesRegex(ValueError,"reuse initial pixels"):
                extend_unique([item(1)],seen)
            invalid = item()
            invalid["record"]["identity"] = 1
            with self.assertRaisesRegex(ValueError,"reuse slot"):
                extend_unique([invalid],seen)

    def test_mobile_attachments_hold_geometry_and_invert(self):
        source = source_text(ROOT)
        self.assertFalse(any(isinstance(z,(ast.Import,ast.ImportFrom)) for z in ast.walk(ast.parse(source))))
        result,_ = invoke(source+"""
def propose(data):
    a,b = np.array([6.,10.125,.875]),np.array([19.,10.125,.953125])
    decode,n = variation((True,a,b),56.)
    assert n==3
    return [decode(u) for u in np.vstack((np.zeros(n),np.eye(n),-np.eye(n)))]
""",{})
        self.assertEqual(len(result),7)
        self.assertGreater(len({str(z["nodes"]) for z in result}),2)
        for item in result:
            state = assemble(item,q.joint_empty()[0])
            g = state.graph
            self.assertEqual(g.nodes[g.nodes[:,0].argmin()].tolist(),[6.,10.125,.875])
            self.assertEqual(g.nodes[g.nodes[:,0].argmax()].tolist(),[19.,10.125,.953125])
            self.assertEqual(t.f.wire(q.serial(t.f.restore(q.serial(state)))),t.f.wire(q.serial(state)))
            self.assertEqual(audit.obs.facts(state)["key"],[0,2])
            self.assertEqual(audit.obs.facts(state)["uncertified"],[])
            self.assertGreater(a.axis_quality(g)["shortest_edge"],1.5)
        changed = result[0]
        changed["controls"][0][0][0] += .125
        with self.assertRaisesRegex(ValueError,"changed handles"):
            assemble(changed,q.joint_empty()[0])

    def test_clear_release_tracks_residual_and_relabeling(self):
        result,_ = invoke(source_text(ROOT)+"""
def propose(data):
    labels = [0,1,2,3]
    for order in (labels,labels[::-1],[3,0,2,1]):
        rows = [dict(pair=[order[i],order[j]],failures=int(i==0 and j>1),
                     peaks=[.8 if i==0 and j>1 else .4]*7)
                for i in labels for j in labels if i<j]
        start = pivot(rows,labels)
        assert start==order[0]
        pressure = {order[i]:v for i,v in enumerate([0.,.95,.7,.8])}
        assert frontier(rows,labels,start,pressure)==order[1]
        pressure[order[1]] = .5
        assert frontier(rows,labels,start,pressure)==order[3]
        assert pivot([dict(z,failures=0) for z in rows],labels) is None
    return True
""",{})
        self.assertTrue(result)

    def test_interaction_screen_all_crossed_offsets(self):
        # Artificial points with no geometry, real operator, tiny transform subset.
        line = [[-2.,0.],[0.,0.],[2.,0.]]
        corner = [[-2.,0.],[0.,1.],[2.,0.]]
        points = [line,corner]
        pairs = [dict(pair=[i,j],failures=0,peaks=[.4]*7,
                      witnesses={str(k):[points[k%2]]*7 for k in (i,j)}) for i,j in combinations(range(4),2)]
        choices = [dict(clouds=[[p]]+[[p,line,corner]]*6,veto=k==1) for k,p in enumerate(points)]
        data = dict(pairs=pairs,sites=[3,1],maps=a.MATRICES[[0,17,301]].tolist(),views=[choices,choices])
        result,_ = invoke(source_text(ROOT)+"\npropose = rank_block\n",data)
        self.assertEqual(len(result["cross"]["order"]),55)
        self.assertEqual(len(result["options"]),8)
        self.assertFalse(result["options"][result["selected"]]["key"][0])
        from verify_block import judge_selection
        stub = dict(pool=[dict(program=0),dict(program=1)])
        answer = dict(selection=result,active=result["active"],attempts=result["picks"],blocks=[stub,stub])
        judge_selection(data,answer)
        result["options"][0]["peaks"][0] += .1
        with self.assertRaises(AssertionError):
            judge_selection(data,answer)


if __name__=="__main__":
    unittest.main()
